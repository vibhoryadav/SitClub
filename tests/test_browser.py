import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings

from repositories.models import Repository
from repositories.storage import initialize_repository, repository_path


class BrowserTests(TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        storage = self.root / "storage"
        storage.mkdir()
        settings = override_settings(GIT_ROOT=storage)
        settings.enable()
        self.addCleanup(settings.disable)
        owner = get_user_model().objects.create_user("browser-owner")
        self.repo = Repository.objects.create(owner=owner, name="example", private=False)
        initialize_repository(self.repo.pk)
        self.source = self.root / "source"
        self.source.mkdir()
        self.git("init", "--initial-branch=main")
        self.client = Client(HTTP_HOST="localhost")
        self.url = "/repositories/browser-owner/example/"
        self.readme = "# Example\n\n- Run `git fetch`\n\n<script>alert(1)</script>\n"
        (self.source / "README.md").write_text(self.readme)
        (self.source / "docs").mkdir()
        (self.source / "docs" / "a & b.txt").write_text("first\n")
        (self.source / "pointer").symlink_to("/etc/passwd")
        (self.source / "data.bin").write_bytes(b"\0\xff")
        self.git("add", ".")
        self.git("commit", "-m", "Initial import")
        self.initial = self.git("rev-parse", "HEAD")
        self.push("main")

    def git(self, *args):
        env = os.environ | {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        return subprocess.run(
            ["git", "-c", "user.name=Browser Test", "-c", "user.email=test@example.test", *args],
            cwd=self.source, env=env, capture_output=True, text=True, check=True, timeout=10,
        ).stdout.strip()

    def push(self, branch):
        self.git("push", str(repository_path(self.repo.pk)), branch)

    def test_tree_blob_and_readme(self):
        page = self.client.get(self.url)
        self.assertContains(page, "<h3>Example</h3>", html=True)
        self.assertContains(page, "<code>git fetch</code>", html=True)
        self.assertContains(page, "&lt;script&gt;alert(1)&lt;/script&gt;")
        self.assertNotContains(page, "<script>")
        self.assertContains(page, "Symbolic link")
        self.assertContains(self.client.get(self.url, {"path": "docs"}), "a &amp; b.txt")
        self.assertContains(self.client.get(self.url, {"path": "docs/a & b.txt"}), "first")
        self.assertContains(self.client.get(self.url, {"path": "data.bin"}), "no text preview")
        raw = self.client.get(self.url + "raw/", {"path": "README.md"})
        self.assertEqual(raw.content.decode(), self.readme)
        self.assertEqual(raw["Content-Type"], "text/plain; charset=utf-8")
        self.assertEqual(raw["X-Content-Type-Options"], "nosniff")

    def test_branches_history_and_diffs(self):
        self.git("checkout", "-b", "feature/notes")
        (self.source / "docs" / "a & b.txt").write_text("second <script>\n")
        self.git("commit", "-am", "Update notes")
        head = self.git("rev-parse", "HEAD")
        self.push("feature/notes")
        branch = {"branch": "feature/notes"}
        self.assertContains(self.client.get(self.url), "feature/notes")
        history = self.client.get(self.url + "commits/", branch)
        self.assertContains(history, "Initial import")
        self.assertContains(history, "Update notes")
        diff = self.url + f"commits/{head}/"
        self.assertContains(self.client.get(diff, branch), "+second &lt;script&gt;")
        self.assertEqual(self.client.get(diff).status_code, 404)
        self.assertContains(self.client.get(self.url + f"commits/{self.initial}/"), "+first")
        with patch("repositories.browse.HISTORY_PAGE_SIZE", 1):
            self.assertContains(self.client.get(self.url + "commits/", branch), "Older commits")
            older = self.client.get(self.url + "commits/", branch | {"offset": 1})
            self.assertContains(older, "Initial import")
            self.assertNotContains(older, "Update notes")
        with patch("repositories.browse.MAX_DIFF", 10):
            self.assertContains(self.client.get(diff, branch), "diff exceeds the browser limits")

    def test_lookup_rejects_invalid_paths_and_refs(self):
        for path in ("../README.md", "docs/../README.md", "/README.md", ":(glob)*", "pointer", "pointer/x"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(self.url + "raw/", {"path": path}).status_code, 404)
        for branch in ("--all", "main~1", "refs/heads/main", "missing"):
            self.assertEqual(self.client.get(self.url, {"branch": branch}).status_code, 404)
        with patch("repositories.browse.MAX_FILE", 2):
            self.assertEqual(self.client.get(self.url + "raw/", {"path": "README.md"}).status_code, 413)

    def test_private_and_missing_routes_match(self):
        self.repo.private = True
        self.repo.save()
        for suffix in ("", "raw/?path=README.md", "commits/", f"commits/{self.initial}/"):
            private = self.client.get(self.url + suffix)
            missing = self.client.get(self.url.replace("example", "missing") + suffix)
            self.assertEqual(private.status_code, 404)
            self.assertEqual(private.content, missing.content)
        self.client.force_login(self.repo.owner)
        self.assertContains(self.client.get(self.url), "README.md")
