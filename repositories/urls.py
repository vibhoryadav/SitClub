from django.urls import path, re_path

from . import collaborator_views, issue_views, views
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
    path("repositories/<slug:owner>/<slug:name>/collaborators/", collaborator_views.collaborators,
         name="repository-collaborators"),
    path("repositories/<slug:owner>/<slug:name>/collaborators/<int:member_id>/remove/",
         collaborator_views.remove_collaborator, name="repository-remove-collaborator"),
    path("repositories/<slug:owner>/<slug:name>/issues/", issue_views.issues, name="repository-issues"),
    path("repositories/<slug:owner>/<slug:name>/issues/new/", issue_views.new_issue, name="repository-new-issue"),
    path("repositories/<slug:owner>/<slug:name>/issues/<int:issue_id>/", issue_views.issue_detail,
         name="repository-issue"),
    path("repositories/<slug:owner>/<slug:name>/issues/<int:issue_id>/state/", issue_views.change_state,
         name="repository-issue-state"),
    re_path(r"^git/(?P<owner>[a-z0-9-]{3,39})/(?P<name>[a-z0-9][a-z0-9_-]{0,62})\.git/(?P<endpoint>.*)$",
            git_http, name="git-http"),
]
