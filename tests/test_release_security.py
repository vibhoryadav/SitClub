from django.test import Client, TestCase, override_settings

from accounts.forms import SignInForm, SignUpForm


class ReleaseSecurityTests(TestCase):
    def test_bounded_login_and_registration_passwords(self):
        password = "x" * 1025
        login = SignInForm(data={"username": "test-user", "password": password})
        registration = SignUpForm(data={
            "username": "test-user", "password1": password, "password2": password,
            "terms": "on", "adult": "on",
        })
        self.assertIn("password", login.errors)
        self.assertIn("password1", registration.errors)

    @override_settings(SECURE_SSL_REDIRECT=True, SECURE_PROXY_SSL_HEADER=None,
                       SESSION_COOKIE_SECURE=True, CSRF_COOKIE_SECURE=True)
    def test_https_redirect_ignores_untrusted_forwarded_scheme(self):
        browser = Client(HTTP_HOST="localhost")
        redirect = browser.get("/sign-in/", HTTP_X_FORWARDED_PROTO="https")
        self.assertEqual(redirect.status_code, 301)
        self.assertEqual(redirect["Location"], "https://localhost/sign-in/")
        response = browser.get("/sign-in/", secure=True)
        self.assertTrue(response.cookies["csrftoken"]["secure"])
        self.assertEqual(response.cookies["csrftoken"]["samesite"], "Lax")

    def test_forwarded_host_does_not_override_host_validation(self):
        browser = Client(HTTP_HOST="untrusted.example")
        response = browser.get("/", HTTP_X_FORWARDED_HOST="localhost")
        self.assertEqual(response.status_code, 400)
