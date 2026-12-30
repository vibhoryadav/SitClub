from django.contrib.auth import get_user_model
from django.test import Client, TestCase

from core.models import SiteSettings
from core.policies import POLICIES


class SiteSettingsTests(TestCase):
    def setUp(self):
        self.browser = Client(HTTP_HOST="localhost", enforce_csrf_checks=True)
        users = get_user_model().objects
        self.staff = users.create_user("site-operator", is_staff=True)
        self.member = users.create_user("site-member")

    def settings_data(self):
        return {
            "operator_name": "Test Operator",
            "operator_contact": "operator@example.test",
            "operator_address": "Test address",
            "repository_limit_mib": 2,
            **{field: f"{title} text" for title, field in POLICIES.values()},
        }

    def test_public_drafts_and_setup_notice(self):
        for slug, (title, _) in POLICIES.items():
            response = self.browser.get(f"/legal/{slug}/")
            self.assertContains(response, f"<h1>{title}</h1>", html=True)
            self.assertContains(response, "draft and needs review")
            self.assertContains(response, "Operator details are incomplete")
        self.assertContains(self.browser.get("/legal/refunds/"), "no purchases")
        self.assertEqual(self.browser.get("/legal/missing/").status_code, 404)

    def test_staff_edits_policies_and_closes_or_reopens_registration(self):
        self.browser.force_login(self.staff)
        self.browser.get("/admin/")
        data = self.settings_data() | {"privacy_policy": "First line\n\n<script>bad</script>"}
        response = self.browser.post("/admin/", data, HTTP_X_CSRFTOKEN=self.browser.cookies["csrftoken"].value)
        self.assertRedirects(response, "/admin/?saved=1")
        self.assertContains(self.browser.get("/admin/?saved=1"), 'role="status"')
        settings = SiteSettings.objects.get()
        self.assertEqual(settings.storage_limit_bytes, 2 * 1024 * 1024)
        public = Client(HTTP_HOST="localhost")
        policy = public.get("/legal/privacy/")
        self.assertContains(policy, "Test Operator")
        self.assertContains(policy, "operator@example.test")
        self.assertContains(policy, "&lt;script&gt;bad&lt;/script&gt;")
        self.assertNotContains(policy, "Operator details are incomplete")
        self.assertNotContains(policy, "<script>bad</script>")
        self.assertEqual(public.get("/sign-up/").status_code, 403)
        self.assertEqual(public.post("/sign-up/", {"username": "blocked-account"}).status_code, 403)
        self.assertFalse(get_user_model().objects.filter(username="blocked-account").exists())
        self.assertEqual(self.browser.post("/admin/", data | {"signups_open": "on"},
                                          HTTP_X_CSRFTOKEN=self.browser.cookies["csrftoken"].value).status_code, 302)
        for route in ("/sign-up/", "/sign-in/"):
            form_page = public.get(route)
            self.assertContains(form_page, 'id="main" class="content" tabindex="-1"')
            self.assertNotContains(form_page, "autofocus")

    def test_admin_authorization_csrf_and_accessible_errors(self):
        self.assertEqual(self.browser.get("/admin/").status_code, 404)
        self.browser.force_login(self.member)
        self.assertEqual(self.browser.get("/admin/").status_code, 404)
        self.browser.get("/")
        # Visiting a form sets a CSRF cookie for an authorized POST attempt.
        self.browser.get("/repositories/new/")
        token = self.browser.cookies["csrftoken"].value
        self.assertEqual(self.browser.post("/admin/", self.settings_data(), HTTP_X_CSRFTOKEN=token).status_code, 404)
        self.browser.force_login(self.staff)
        self.assertEqual(self.browser.post("/admin/", self.settings_data()).status_code, 403)
        response = self.browser.post("/admin/", self.settings_data() | {"repository_limit_mib": 0},
                                     HTTP_X_CSRFTOKEN=token)
        self.assertContains(response, 'role="alert"')
        self.assertContains(response, 'href="#id_repository_limit_mib"')
        self.assertContains(response, 'for="id_repository_limit_mib"')
        self.assertContains(response, 'aria-invalid="true"')
        self.assertFalse(SiteSettings.objects.exists())
