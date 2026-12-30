from django.contrib.auth import get_user_model
from django.test import Client, TestCase

from repositories.models import Collaborator, Comment, Issue, Repository

User = get_user_model()


class IssueTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("issue-owner", password="local-anteater-42")
        self.reader = User.objects.create_user("issue-reader", password="local-anteater-42")
        self.writer = User.objects.create_user("issue-writer")
        self.stranger = User.objects.create_user("issue-stranger")
        self.repo = Repository.objects.create(owner=self.owner, name="bugs")
        Collaborator.objects.create(repository=self.repo, user=self.reader, role="read")
        Collaborator.objects.create(repository=self.repo, user=self.writer, role="write")
        self.url = "/repositories/issue-owner/bugs/"
        self.client = Client(HTTP_HOST="localhost")

    def test_private_issue_lifecycle_and_rendering(self):
        self.client.force_login(self.reader)
        opened = self.client.post(self.url + "issues/new/", {
            "title": "Fix <script>", "body": "First line\nSecond <img>",
        })
        self.assertEqual(opened.status_code, 302)
        issue = Issue.objects.get(repository=self.repo)
        location = opened["Location"]
        self.assertEqual(issue.author_id, self.reader.pk)
        self.assertContains(self.client.get(location), "Fix &lt;script&gt;")
        self.assertContains(self.client.get(location), "Second &lt;img&gt;")
        self.assertEqual(self.client.post(location, {"body": "<script>comment</script>"}).status_code, 302)
        self.assertContains(self.client.get(location), "&lt;script&gt;comment&lt;/script&gt;")
        self.assertEqual(self.client.get(location + "state/").status_code, 405)
        self.assertEqual(self.client.post(location + "state/", {"state": "closed"}).status_code, 302)
        self.assertNotContains(self.client.get(self.url + "issues/"), "Fix &lt;script&gt;")
        self.assertContains(self.client.get(self.url + "issues/?state=closed"), "Fix &lt;script&gt;")
        self.client.force_login(self.writer)
        self.assertEqual(self.client.post(location + "state/", {"state": "open"}).status_code, 302)
        issue.refresh_from_db()
        self.assertTrue(issue.is_open)

    def test_access_scope_and_input_validation(self):
        issue = Issue.objects.create(repository=self.repo, author=self.owner, title="Private issue")
        location = f"{self.url}issues/{issue.pk}/"
        self.assertEqual(self.client.get(location).status_code, 404)
        self.assertEqual(self.client.get(self.url + "issues/").status_code, 404)
        self.client.force_login(self.stranger)
        self.assertEqual(self.client.post(location, {"body": "No access"}).status_code, 404)
        self.assertEqual(self.client.get(self.url + "issues/new/").status_code, 404)
        self.client.force_login(self.reader)
        self.assertEqual(self.client.post(location + "state/", {"state": "closed"}).status_code, 404)
        self.assertContains(self.client.post(location, {"body": " "}), "Check the errors below")
        self.assertContains(self.client.post(location, {"body": "x" * 10001}), "Check the errors below")
        self.assertContains(self.client.post(self.url + "issues/new/", {"title": "x" * 161}),
                            "Check the errors below")
        self.assertFalse(Comment.objects.exists())
        other = Repository.objects.create(owner=self.owner, name="other", private=False)
        issue.repository = other
        issue.save()
        self.assertEqual(self.client.get(location).status_code, 404)
        self.client.logout()
        public_url = location.replace("/bugs/", "/other/")
        self.assertContains(self.client.get(public_url), "Private issue")
        self.assertEqual(self.client.post(public_url, {"body": "Anonymous"}).status_code, 404)

    def test_account_deletion_anonymizes_foreign_issues_and_comments(self):
        issue = Issue.objects.create(repository=self.repo, author=self.reader, title="Keep this report")
        comment = Comment.objects.create(issue=issue, author=self.reader, body="Keep this comment")
        self.client.force_login(self.reader)
        self.assertEqual(self.client.post("/account/delete/", {"password": "local-anteater-42"}).status_code, 302)
        issue.refresh_from_db()
        comment.refresh_from_db()
        self.assertIsNone(issue.author_id)
        self.assertIsNone(comment.author_id)
        self.assertFalse(self.repo.collaborators.filter(role="read").exists())
        self.client.force_login(self.owner)
        response = self.client.get(f"{self.url}issues/{issue.pk}/")
        self.assertContains(response, "Deleted account")
        self.assertContains(response, "Keep this comment")

    def test_mutations_require_csrf(self):
        issue = Issue.objects.create(repository=self.repo, author=self.owner, title="Check CSRF")
        strict = Client(HTTP_HOST="localhost", enforce_csrf_checks=True)
        strict.force_login(self.owner)
        for route in ("collaborators/", "collaborators/1/remove/", "issues/new/",
                      f"issues/{issue.pk}/", f"issues/{issue.pk}/state/"):
            with self.subTest(route=route):
                self.assertEqual(strict.post(self.url + route).status_code, 403)
