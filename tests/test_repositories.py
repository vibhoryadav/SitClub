import base64
import gzip
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.test import Client, LiveServerTestCase, override_settings

from core.models import SiteSettings
from repositories.models import AccessToken, Collaborator, Repository
from repositories.storage import repository_path
from repositories.tokens import issue_token

User = get_user_model()


class RepositoryTests(LiveServerTestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        settings = override_settings(GIT_ROOT=self.directory / "git-data")
        settings.enable()
        self.addCleanup(settings.disable)
        self.owner = User.objects.create_user("owner", password="local-anteater-42")
        self.outsider = User.objects.create_user("outsider")
        self.browser = Client(HTTP_HOST="localhost", enforce_csrf_checks=True)
        self.browser.force_login(self.owner)
        self.post("/repositories/new/", {"name": "project", "private": "on"})
        self.repo = Repository.objects.get()
        self.secret = issue_token(self.owner, "Test")
        self.git_path = "/git/owner/project.git"
        self.web_path = "/repositories/owner/project/"

    def post(self, url, data):
        if url.endswith("/revoke/"):
            page = "/account/tokens/"
        elif url.endswith("/remove/"):
            page = url.removesuffix("/remove/").rsplit("/", 1)[0] + "/"
        else:
            page = url
        self.browser.get(page)
        return self.browser.post(url, data, HTTP_X_CSRFTOKEN=self.browser.cookies["csrftoken"].value)

    def auth(self, user, secret):
        encoded = base64.b64encode(f"{user}:{secret}".encode()).decode()
        return f"Basic {encoded}"

    def git(self, *args, auth=None, success=True):
        env = os.environ | {"GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_GLOBAL": os.devnull,
                            "GIT_CONFIG_NOSYSTEM": "1"}
        command = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.test"]
        if auth:
            env.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="http.extraHeader",
                       GIT_CONFIG_VALUE_0=f"Authorization: {auth}")
        result = subprocess.run(command + list(args), cwd=self.directory,
                                env=env, capture_output=True, text=True, timeout=25)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result

    def test_private_git_round_trip_and_revocation(self):
        remote = self.live_server_url + self.git_path
        auth = self.auth("owner", self.secret)
        self.git("init", "--initial-branch=main", "source")
        (self.directory / "source" / "readme.txt").write_text("first commit")
        self.git("-C", "source", "add", "readme.txt")
        self.git("-C", "source", "commit", "-m", "First")
        hook = repository_path(self.repo.pk) / "hooks" / "pre-receive"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o700)
        self.git("-C", "source", "push", remote, "main", auth=auth)
        self.assertContains(self.browser.get(self.web_path), "readme.txt")
        self.assertContains(self.browser.get(self.web_path + "commits/"), "First")
        self.git("clone", remote, "clone", auth=auth)
        self.assertEqual((self.directory / "clone" / "readme.txt").read_text(), "first commit")
        self.git("-C", "clone", "fetch", "origin", auth=auth)
        self.repo.private = False
        self.repo.save()
        self.git("clone", remote, "public-clone")
        other_token = issue_token(self.outsider, "Not an owner")
        self.git("-C", "source", "push", remote, "main:other", auth=self.auth("outsider", other_token),
                 success=False)
        self.repo.private = True
        self.repo.save()
        token = AccessToken.objects.get(prefix=self.secret[:16])
        self.assertNotIn(self.secret, token.digest)
        self.assertEqual(self.post(f"/account/tokens/{token.pk}/revoke/", {}).status_code, 302)
        self.git("-C", "clone", "fetch", "origin", auth=auth, success=False)

    def test_collaborator_git_roles_and_removal(self):
        remote = self.live_server_url + self.git_path
        auth = self.auth("outsider", issue_token(self.outsider, "Member token"))
        owner_auth = self.auth("owner", self.secret)
        self.git("init", "--initial-branch=main", "source")
        self.git("-C", "source", "commit", "--allow-empty", "-m", "First")
        self.git("-C", "source", "push", remote, "main", auth=owner_auth)
        collaborators = self.web_path + "collaborators/"
        self.assertEqual(self.post(collaborators, {"username": "outsider", "role": "read"}).status_code, 302)
        self.git("clone", remote, "member-clone", auth=auth)
        self.git("-C", "source", "push", remote, "main:collaboration", auth=auth, success=False)
        self.assertEqual(self.post(collaborators, {"username": "outsider", "role": "write"}).status_code, 302)
        self.git("-C", "source", "push", remote, "main:collaboration", auth=auth)
        outsider = Client(HTTP_HOST="localhost")
        outsider.force_login(self.outsider)
        self.assertContains(outsider.get(self.web_path), "project")
        self.assertContains(outsider.get("/account/"), "owner/project")
        self.assertEqual(outsider.get(collaborators).status_code, 404)
        self.assertEqual(outsider.post(self.web_path + "settings/", {"delete": "yes"}).status_code, 404)
        member = Collaborator.objects.get(repository=self.repo, user=self.outsider)
        self.assertEqual(self.post(f"{collaborators}{member.pk}/remove/", {}).status_code, 302)
        self.git("-C", "member-clone", "fetch", "origin", auth=auth, success=False)
        self.assertEqual(outsider.get(self.web_path).status_code, 404)

    def test_private_resources_and_invalid_routes(self):
        client = Client(HTTP_HOST="localhost")
        for path, missing in (
            (self.web_path, self.web_path.replace("project", "absent")),
            (self.git_path + "/info/refs?service=git-upload-pack",
             self.git_path.replace("project", "absent") + "/info/refs?service=git-upload-pack"),
        ):
            for header in ("", "Basic !", self.auth("owner", self.secret[:-1] + "!")):
                private = client.get(path, HTTP_AUTHORIZATION=header)
                unknown = client.get(missing, HTTP_AUTHORIZATION=header)
                self.assertEqual(private.status_code, 404)
                self.assertEqual(private.content, unknown.content)
                self.assertEqual(dict(private.headers), dict(unknown.headers))
        auth = self.auth("owner", self.secret)
        for suffix in ("/objects/info/packs", "/info/refs?service=other", "/../info/refs"):
            self.assertEqual(client.get(self.git_path + suffix, HTTP_AUTHORIZATION=auth).status_code, 404)

    def test_repository_and_account_lifecycle(self):
        path = repository_path(self.repo.pk)
        self.assertTrue(path.is_dir())
        self.assertContains(self.post("/repositories/new/", {"name": "../escape"}), "Use lowercase")
        settings_url = self.web_path + "settings/"
        response = self.post(settings_url, {"name": "renamed", "private": "on"})
        self.assertEqual(response["Location"], "/repositories/owner/renamed/")
        self.assertTrue(path.is_dir())
        self.assertEqual(self.browser.get(self.web_path).status_code, 404)
        self.assertEqual(self.post("/repositories/owner/renamed/settings/", {"delete": "yes"}).status_code, 302)
        self.assertFalse(path.exists())
        self.post("/repositories/new/", {"name": "second"})
        new_path = repository_path(Repository.objects.get().pk)
        self.assertEqual(self.post("/account/delete/", {"password": "local-anteater-42"}).status_code, 302)
        self.assertFalse(new_path.exists())
        self.assertFalse(AccessToken.objects.filter(owner=self.owner).exists())

    @override_settings(GIT_MAX_PUSH=64)
    def test_git_size_limit(self):
        client = Client(HTTP_HOST="localhost")
        response = client.post(self.git_path + "/git-receive-pack", b"x" * 65,
                               content_type="application/x-git-receive-pack-request",
                               HTTP_AUTHORIZATION=self.auth("owner", self.secret))
        self.assertEqual(response.status_code, 413)

        compressed = client.post(
            self.git_path + "/git-receive-pack", gzip.compress(b"x" * 200),
            content_type="application/x-git-receive-pack-request",
            HTTP_CONTENT_ENCODING="gzip",
            HTTP_AUTHORIZATION=self.auth("owner", self.secret),
        )
        self.assertEqual(compressed.status_code, 413)

    @override_settings(GIT_STORAGE_LIMIT=1)
    def test_storage_admission_limit(self):
        client = Client(HTTP_HOST="localhost")
        response = client.post(
            self.git_path + "/git-receive-pack", b"0000",
            content_type="application/x-git-receive-pack-request",
            HTTP_AUTHORIZATION=self.auth("owner", self.secret),
        )
        self.assertContains(response, "storage limit", status_code=413)

    def test_configured_storage_limit_applies_to_git_pushes(self):
        SiteSettings.objects.create(repository_limit_mib=1)
        (repository_path(self.repo.pk) / "operator-test-padding").write_bytes(b"x" * (1024 * 1024))
        client = Client(HTTP_HOST="localhost")
        response = client.post(
            self.git_path + "/git-receive-pack", b"0000",
            content_type="application/x-git-receive-pack-request",
            HTTP_AUTHORIZATION=self.auth("owner", self.secret),
        )
        self.assertContains(response, "storage limit", status_code=413)

    def test_token_is_shown_once_and_csrf_protected(self):
        response = self.post("/account/tokens/", {"label": "Notebook"})
        token = AccessToken.objects.get(label="Notebook")
        self.assertContains(response, token.prefix + ".")
        self.assertNotContains(self.browser.get("/account/tokens/"), token.prefix + ".")
        self.assertEqual(self.browser.post(f"/account/tokens/{token.pk}/revoke/").status_code, 403)
