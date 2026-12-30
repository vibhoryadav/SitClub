from django.urls import include, path

from core.views import home
from core.site_views import legal_page, site_settings

urlpatterns = [
    path("", include("accounts.urls")),
    path("", include("repositories.urls")),
    path("", home, name="home"),
    path("legal/<slug:policy>/", legal_page, name="legal-page"),
    path("admin/", site_settings, name="site-settings"),
]
