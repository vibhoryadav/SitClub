import logging
import subprocess

from django import forms
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import HttpResponse, HttpResponseNotFound
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from accounts.permissions import can_manage_repository, can_read_repository

from . import browse
from .readme import render_readme
from .models import AccessToken, Repository
from .storage import initialize_repository, remove_repository, storage_lock
from .tokens import issue_token

logger = logging.getLogger(__name__)


class RepositoryForm(forms.ModelForm):
    class Meta:
        model = Repository
        fields = ("name", "private")


class TokenForm(forms.Form):
    label = forms.CharField(max_length=64)


def not_found():
    return HttpResponseNotFound("Repository not found")


@login_required
@require_http_methods(["GET", "POST"])
def create(request):
    form = RepositoryForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        repo = form.save(commit=False)
        repo.owner = request.user
        with storage_lock():
            try:
                with transaction.atomic():
                    repo.save(force_insert=True)
                    initialize_repository(repo.id)
            except IntegrityError:
                remove_repository(repo.id)
                form.add_error("name", "You already have a repository with this name.")
            except (OSError, subprocess.SubprocessError):
                remove_repository(repo.id)
                logger.exception("Could not initialize repository")
                form.add_error(None, "Could not initialize repository.")
            else:
                return redirect("repository", owner=repo.owner.username, name=repo.name)
    return render(request, "accounts/form.html", {"title": "Create repository", "form": form})


@require_http_methods(["GET"])
def detail(request, owner, name, page="code", oid=None):
    repo = Repository.objects.select_related("owner").filter(owner__username=owner, name=name).first()
    if not repo or not can_read_repository(request.user, repo):
        return not_found()
    context = {
        "repo": repo,
        "can_manage": can_manage_repository(request.user, repo),
        "page": page,
    }
    try:
        options = browse.branches(repo)
        if not options and request.GET.get("branch") is not None:
            raise browse.MissingObject
        branch = browse.selected_branch(options, request.GET.get("branch"))
        context.update(branches=options, branch=branch)
        path = request.GET.get("path", "")
        if branch:
            tip = options[branch][0]
            if page == "history":
                load_history(request, context, repo, tip)
            elif page == "diff":
                context.update(diff=browse.commit_diff(repo, tip, oid), oid=oid)
            else:
                raw_response = load_tree(context, repo, tip, path, raw=page == "raw")
                if raw_response is not None:
                    raw_response["Cache-Control"] = "no-store"
                    return raw_response
        elif page in {"raw", "diff"} or path:
            raise browse.MissingObject
    except browse.MissingObject:
        return not_found()
    except browse.BrowseLimit:
        return HttpResponse("Git data exceeds the browser limits.", status=413)
    except OSError:
        logger.exception("Repository browser unavailable")
        return HttpResponse("Repository browser unavailable.", status=503)
    response = render(request, "repositories/detail.html", context)
    response["Cache-Control"] = "no-store"
    return response


def load_history(request, context, repo, tip):
    offset = request.GET.get("offset", "0")
    if not offset.isascii() or not offset.isdecimal() or len(offset) > 6:
        raise browse.MissingObject
    offset = int(offset)
    size = browse.HISTORY_PAGE_SIZE
    commits = browse.commit_history(repo, tip, offset)
    context.update(
        commits=commits[:size],
        previous_offset=max(0, offset - size) if offset else None,
        next_offset=offset + size if len(commits) > size and offset + size < 1_000_000 else None,
    )


def load_tree(context, repo, tip, path, raw):
    entry = browse.find_entry(repo, tip, path) if path else None
    if raw:
        if not entry:
            raise browse.MissingObject
        return HttpResponse(browse.blob(repo, entry), content_type="text/plain; charset=utf-8")
    parts = path.split("/") if path else []
    context["breadcrumbs"] = [(part, "/".join(parts[:index])) for index, part in enumerate(parts, 1)]
    if entry and entry.kind == "blob":
        context.update(file=entry, file_text=browse.plain_text(browse.blob(repo, entry)))
        return None
    entries = browse.tree_entries(repo, entry.oid if entry else tip, path)
    context["entries"] = entries
    readme = next((item for item in entries if item.kind == "blob" and
                   item.name.lower() in {"readme.md", "readme.markdown", "readme.txt", "readme"}), None)
    if readme:
        try:
            text = browse.plain_text(browse.blob(repo, readme))
        except browse.BrowseLimit:
            text = None
        if text is not None:
            context.update(readme=readme, readme_html=render_readme(text))
    return None


@login_required
@require_http_methods(["GET", "POST"])
def settings_view(request, owner, name):
    with storage_lock():
        repo = Repository.objects.select_related("owner").filter(owner__username=owner, name=name).first()
        if not repo or not can_manage_repository(request.user, repo):
            return not_found()
        if request.method == "POST" and request.POST.get("delete") == "yes":
            with transaction.atomic():
                repo_id = repo.pk
                repo.delete()
                transaction.on_commit(lambda: remove_repository(repo_id))
            return redirect("account")
        form = RepositoryForm(request.POST if request.method == "POST" else None, instance=repo)
        if request.method == "POST" and form.is_valid():
            try:
                with transaction.atomic():
                    form.save()
            except IntegrityError:
                form.add_error("name", "You already have a repository with this name.")
            else:
                return redirect("repository", owner=owner, name=repo.name)
    return render(request, "repositories/settings.html", {"form": form, "repo": repo})


@login_required
@require_http_methods(["GET", "POST"])
def tokens(request):
    form = TokenForm(request.POST if request.method == "POST" else None)
    secret = None
    if request.method == "POST" and form.is_valid():
        with storage_lock():
            secret = issue_token(request.user, form.cleaned_data["label"])
        form = TokenForm()
    return render(request, "repositories/tokens.html", {
        "form": form, "secret": secret, "tokens": AccessToken.objects.filter(owner=request.user),
    })


@login_required
@require_POST
def revoke_token(request, token_id):
    with storage_lock():
        get_object_or_404(AccessToken, owner=request.user, pk=token_id).delete()
    return redirect("git-tokens")
