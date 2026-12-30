from django.contrib.auth.models import AnonymousUser
from django.test import Client, TestCase

from accounts.models import User
from accounts.permissions import can_manage_account

PASSWORD = "local-only-anteater-42"


class AccountTests(TestCase):
    def setUp(self):
        self.client = Client(HTTP_HOST="localhost")
        self.registration = {
            "username": "Club-Owner", "password1": PASSWORD, "password2": PASSWORD,
            "terms": "on", "adult": "on",
        }

    def test_signup_and_signin(self):
        response = self.client.get("/sign-up/")
        self.assertNotContains(response, 'checked')
        self.assertRedirects(self.client.post("/sign-up/", self.registration), "/sign-in/")
        user = User.objects.get(username="club-owner")
        self.assertTrue(user.check_password(PASSWORD))
        self.assertIsNotNone(user.terms_accepted_at)
        self.assertIsNotNone(user.adult_declared_at)
        self.assertRedirects(self.client.post("/sign-in/", {
            "username": "CLUB-OWNER", "password": PASSWORD,
        }), "/account/")
        self.assertEqual(self.client.get("/account/")["Cache-Control"], "no-store")
        self.assertEqual(self.client.get("/sign-out/").status_code, 405)
        self.assertRedirects(self.client.post("/sign-out/"), "/")
        self.assertRedirects(self.client.get("/account/"), "/sign-in/?next=/account/")

    def test_signup_validation(self):
        for change in ({"username": "admin"}, {"username": "équipe"}, {"username": "a" * 40},
                       {"username": "ab"}, {"terms": ""}, {"adult": ""},
                       {"password2": "different"}):
            with self.subTest(change=change):
                response = self.client.post("/sign-up/", self.registration | change)
                self.assertContains(response, "Check the errors below")
        self.assertFalse(User.objects.exists())
        User.objects.create_user("club-owner", password=PASSWORD)
        self.assertContains(self.client.post("/sign-up/", self.registration), "already in use")

    def test_change_password_and_delete_account(self):
        user = User.objects.create_user("club-owner", password=PASSWORD)
        self.client.force_login(user)
        replacement = "another-local-anteater-74"
        self.assertRedirects(self.client.post("/account/password/", {
            "old_password": PASSWORD, "new_password1": replacement, "new_password2": replacement,
        }), "/account/")
        user.refresh_from_db()
        self.assertTrue(user.check_password(replacement))
        self.assertContains(self.client.post("/account/delete/", {"password": PASSWORD}),
                            "The password is incorrect")
        self.assertTrue(User.objects.filter(pk=user.pk).exists())
        self.assertRedirects(self.client.post("/account/delete/", {"password": replacement}), "/")
        self.assertFalse(User.objects.filter(pk=user.pk).exists())
        self.assertRedirects(self.client.get("/account/"), "/sign-in/?next=/account/")

    def test_account_permissions_and_csrf(self):
        owner = User.objects.create_user("club-owner", password=PASSWORD)
        other = User.objects.create_user("other-user", password=PASSWORD)
        self.assertTrue(can_manage_account(owner, owner))
        self.assertFalse(can_manage_account(other, owner))
        self.assertFalse(can_manage_account(AnonymousUser(), owner))
        owner.is_active = False
        self.assertFalse(can_manage_account(owner, owner))
        self.assertRedirects(self.client.post("/account/delete/", {"password": PASSWORD}),
                             "/sign-in/?next=/account/delete/")
        csrf_client = Client(enforce_csrf_checks=True, HTTP_HOST="localhost")
        csrf_client.force_login(other)
        for route in ("/account/delete/", "/account/password/", "/sign-out/"):
            self.assertEqual(csrf_client.post(route).status_code, 403)
