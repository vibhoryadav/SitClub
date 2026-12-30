from django import forms
from django.core.paginator import Paginator
from django.http import HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from accounts.permissions import can_change_issue_state, can_participate_in_issues, can_read_repository

from .models import Comment, Issue, Repository
from .storage import storage_lock
from .views import not_found

PAGE_SIZE = 30


class IssueForm(forms.ModelForm):
    class Meta:
        model = Issue
        fields = ("title", "body")


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ("body",)
        labels = {"body": "Comment"}


def readable_repository(request, owner, name):
    repo = Repository.objects.select_related("owner").filter(owner__username=owner, name=name).first()
    return repo if repo and can_read_repository(request.user, repo) else None


def issue_lookup(request, owner, name, issue_id):
    repo = readable_repository(request, owner, name)
    return repo.issues.select_related("author").filter(pk=issue_id).first() if repo else None


@never_cache
@require_http_methods(["GET"])
def issues(request, owner, name):
    repo = readable_repository(request, owner, name)
    if repo is None:
        return not_found()
    state = request.GET.get("state", "open")
    if state not in {"open", "closed"}:
        return HttpResponseBadRequest("Invalid issue state")
    entries = repo.issues.filter(is_open=state == "open").select_related("author").order_by("-id")
    return render(request, "repositories/issues.html", {
        "repo": repo, "state": state, "issues": Paginator(entries, PAGE_SIZE).get_page(request.GET.get("page")),
        "can_participate": can_participate_in_issues(request.user, repo),
    })


@never_cache
@require_http_methods(["GET", "POST"])
def new_issue(request, owner, name):
    form = IssueForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        with storage_lock():
            repo = readable_repository(request, owner, name)
            if repo is None or not can_participate_in_issues(request.user, repo):
                return not_found()
            if form.is_valid():
                issue = form.save(commit=False)
                issue.repository = repo
                issue.author = request.user
                issue.save()
                return redirect("repository-issue", owner=owner, name=name, issue_id=issue.pk)
    else:
        repo = readable_repository(request, owner, name)
        if repo is None or not can_participate_in_issues(request.user, repo):
            return not_found()
    return render(request, "accounts/form.html", {"title": "Open issue", "form": form})


@never_cache
@require_http_methods(["GET", "POST"])
def issue_detail(request, owner, name, issue_id):
    form = CommentForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        with storage_lock():
            issue = issue_lookup(request, owner, name, issue_id)
            if issue is None or not can_participate_in_issues(request.user, issue.repository):
                return not_found()
            if form.is_valid():
                comment = form.save(commit=False)
                comment.issue = issue
                comment.author = request.user
                comment.save()
                page_number = Paginator(issue.comments.order_by("id"), PAGE_SIZE).num_pages
                return redirect(reverse(
                    "repository-issue", kwargs={"owner": owner, "name": name, "issue_id": issue.pk},
                    query={"page": page_number}, fragment=f"comment-{comment.pk}",
                ))
    else:
        issue = issue_lookup(request, owner, name, issue_id)
        if issue is None:
            return not_found()
    return render(request, "repositories/issue.html", {
        "repo": issue.repository, "issue": issue, "form": form,
        "comments": Paginator(issue.comments.select_related("author").order_by("id"), PAGE_SIZE).get_page(
            request.GET.get("page")
        ),
        "can_participate": can_participate_in_issues(request.user, issue.repository),
        "can_change_state": can_change_issue_state(request.user, issue.repository, issue),
    })


@never_cache
@require_POST
def change_state(request, owner, name, issue_id):
    with storage_lock():
        issue = issue_lookup(request, owner, name, issue_id)
        if issue is None or not can_change_issue_state(request.user, issue.repository, issue):
            return not_found()
        state = request.POST.get("state")
        if state not in {"open", "closed"}:
            return HttpResponseBadRequest("Invalid issue state")
        issue.is_open = state == "open"
        issue.save(update_fields=["is_open"])
    return redirect("repository-issue", owner=owner, name=name, issue_id=issue.pk)
