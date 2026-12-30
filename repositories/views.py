import logging
import subprocess

from django import forms
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import HttpResponseNotFound
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from accounts.permissions import can_read_repository, can_write_repository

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
def detail(request, owner, name):
    repo = Repository.objects.select_related("owner").filter(owner__username=owner, name=name).first()
    if not repo or not can_read_repository(request.user, repo):
        return not_found()
    return render(request, "repositories/detail.html", {
        "repo": repo,
        "can_manage": can_write_repository(request.user, repo),
    })


@login_required
@require_http_methods(["GET", "POST"])
def settings_view(request, owner, name):
    with storage_lock():
        repo = Repository.objects.select_related("owner").filter(owner__username=owner, name=name).first()
        if not repo or not can_write_repository(request.user, repo):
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
    return render(request, "repositories/settings.html", {"form": form})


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
