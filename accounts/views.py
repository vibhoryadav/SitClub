from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import PasswordChangeView
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from core.context import current_configuration
from core.models import SiteSettings

from repositories.models import Repository
from repositories.storage import remove_repository, storage_lock

from .forms import AccessiblePasswordChangeForm, DeleteAccountForm, SignUpForm
from .models import User
from .permissions import can_manage_account


@require_http_methods(["GET", "POST"])
def sign_up(request):
    if request.user.is_authenticated:
        return redirect("account")
    if not current_configuration(request).signups_open:
        return render(request, "core/signups-closed.html", status=403)
    form = SignUpForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.terms_accepted_at = user.adult_declared_at = timezone.now()
        try:
            with storage_lock(), transaction.atomic():
                if not SiteSettings.current().signups_open:
                    return render(request, "core/signups-closed.html", status=403)
                user.save()
        except IntegrityError:
            if not User.objects.filter(username__iexact=user.username).exists():
                raise
            form.add_error("username", "This username is already in use.")
        else:
            return redirect("sign-in")
    return render(request, "accounts/form.html", {"title": "Create account", "form": form, "show_terms": True})


def require_account_owner(request):
    if not can_manage_account(request.user, request.user):
        raise PermissionDenied


@login_required
def account(request):
    require_account_owner(request)
    return render(request, "accounts/account.html", {
        "repositories": Repository.objects.filter(owner=request.user).order_by("name"),
        "shared_repositories": Repository.objects.filter(collaborators__user=request.user)
        .select_related("owner").order_by("owner__username", "name"),
    })


class ChangePassword(PasswordChangeView):
    form_class = AccessiblePasswordChangeForm
    template_name = "accounts/form.html"
    extra_context = {"title": "Change password"}
    success_url = reverse_lazy("account")

    def get_form_kwargs(self):
        require_account_owner(self.request)
        return super().get_form_kwargs()


@login_required
@require_http_methods(["GET", "POST"])
def delete_account(request):
    require_account_owner(request)
    form = DeleteAccountForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        with storage_lock(), transaction.atomic():
            user = User.objects.select_for_update().get(pk=request.user.pk)
            if user.check_password(form.cleaned_data["password"]):
                repository_ids = list(Repository.objects.filter(owner=user).values_list("pk", flat=True))
                user.delete()
                for repository_id in repository_ids:
                    transaction.on_commit(lambda pk=repository_id: remove_repository(pk))
                logout(request)
                return redirect("home")
        form.add_error("password", "The password is incorrect.")
    return render(request, "accounts/form.html", {"title": "Delete account", "form": form})
