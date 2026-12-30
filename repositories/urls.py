from django.urls import path, re_path

from . import views
from .git_http import git_http

urlpatterns = [
    path("repositories/new/", views.create, name="new-repository"),
    path("account/tokens/", views.tokens, name="git-tokens"),
    path("account/tokens/<int:token_id>/revoke/", views.revoke_token, name="revoke-token"),
    path("repositories/<slug:owner>/<slug:name>/settings/", views.settings_view, name="repository-settings"),
    path("repositories/<slug:owner>/<slug:name>/", views.detail, name="repository"),
    path("repositories/<slug:owner>/<slug:name>/commits/", views.detail,
         {"page": "history"}, name="repository-history"),
    path("repositories/<slug:owner>/<slug:name>/commits/<slug:oid>/", views.detail,
         {"page": "diff"}, name="repository-diff"),
    path("repositories/<slug:owner>/<slug:name>/raw/", views.detail,
         {"page": "raw"}, name="repository-raw"),
    re_path(r"^git/(?P<owner>[a-z0-9-]{3,39})/(?P<name>[a-z0-9][a-z0-9_-]{0,62})\.git/(?P<endpoint>.*)$",
            git_http, name="git-http"),
]
