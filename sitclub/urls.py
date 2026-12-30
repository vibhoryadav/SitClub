from django.urls import include, path

from core.views import home

urlpatterns = [path("", include("accounts.urls")), path("", home, name="home")]
