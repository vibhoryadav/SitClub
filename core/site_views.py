from django import forms
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from accounts.permissions import can_manage_site
from repositories.storage import storage_lock

from .context import current_configuration
from .models import SiteSettings
from .policies import POLICIES


class SettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = (
            "signups_open", "repository_limit_mib", "operator_name", "operator_contact",
            "operator_address", "privacy_policy", "terms_policy", "cookie_policy", "refund_policy",
        )


@never_cache
@require_http_methods(["GET"])
def legal_page(request, policy):
    if policy not in POLICIES:
        raise Http404
    title, field = POLICIES[policy]
    value = getattr(current_configuration(request), field)
    return render(request, "core/legal.html", {
        "title": title, "policy_text": value,
        "is_draft": value == SiteSettings._meta.get_field(field).get_default(),
    })


@never_cache
@require_http_methods(["GET", "POST"])
def site_settings(request):
    if not can_manage_site(request.user):
        raise Http404
    if request.method == "POST":
        with storage_lock():
            form = SettingsForm(request.POST, instance=SiteSettings.current())
            if form.is_valid():
                form.save()
                return redirect(reverse("site-settings", query={"saved": "1"}))
    else:
        form = SettingsForm(instance=current_configuration(request))
    return render(request, "core/site-settings.html", {"form": form, "saved": request.GET.get("saved") == "1" and request.method == "GET"})
