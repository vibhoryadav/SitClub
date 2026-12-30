from django import forms
from django.contrib.auth import get_user_model
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from accounts.permissions import can_manage_repository

from .models import Collaborator, Repository
from .storage import storage_lock
from .views import not_found


class CollaboratorForm(forms.Form):
    username = forms.CharField(max_length=39, label="Username")
    role = forms.ChoiceField(choices=Collaborator.Role.choices)

    def clean_username(self):
        user = get_user_model().objects.filter(
            username=self.cleaned_data["username"].lower(), is_active=True,
        ).first()
        if user is None:
            raise forms.ValidationError("No active account has this username.")
        return user


def owned_repository(request, owner, name):
    repo = Repository.objects.select_related("owner").filter(owner__username=owner, name=name).first()
    return repo if repo and can_manage_repository(request.user, repo) else None


@require_http_methods(["GET", "POST"])
def collaborators(request, owner, name):
    form = CollaboratorForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        with storage_lock():
            repo = owned_repository(request, owner, name)
            if repo is None:
                return not_found()
            if form.is_valid():
                user = form.cleaned_data["username"]
                if user.pk == repo.owner_id:
                    form.add_error("username", "The owner already manages this repository.")
                else:
                    Collaborator.objects.update_or_create(
                        repository=repo, user=user, defaults={"role": form.cleaned_data["role"]},
                    )
                    return redirect("repository-collaborators", owner=owner, name=name)
    else:
        repo = owned_repository(request, owner, name)
        if repo is None:
            return not_found()
    return render(request, "repositories/collaborators.html", {
        "repo": repo, "form": form,
        "members": repo.collaborators.select_related("user").order_by("user__username"),
    })


@require_POST
def remove_collaborator(request, owner, name, member_id):
    with storage_lock():
        repo = owned_repository(request, owner, name)
        if repo is None:
            return not_found()
        deleted, _ = repo.collaborators.filter(pk=member_id).delete()
        if not deleted:
            return not_found()
    return redirect("repository-collaborators", owner=owner, name=name)
