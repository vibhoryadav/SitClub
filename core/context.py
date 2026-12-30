from .models import SiteSettings


def current_configuration(request):
    if not hasattr(request, "site_configuration"):
        request.site_configuration = SiteSettings.current()
    return request.site_configuration


def site_configuration(request):
    return {"site_configuration": current_configuration(request)}
