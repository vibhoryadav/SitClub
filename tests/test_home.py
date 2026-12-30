from django.test import Client
from django.urls import reverse


def test_home_renders():
    response = Client(HTTP_HOST="localhost").get(reverse("home"))
    assert response.status_code == 200
    assert b"Git hosting for your team" in response.content
    assert b'lang="en"' in response.content
    assert b'href="#main"' in response.content


def test_unknown_route_is_not_found():
    assert Client(HTTP_HOST="localhost").get("/missing/").status_code == 404


def test_security_headers():
    response = Client(HTTP_HOST="localhost").get("/")
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in response["Content-Security-Policy"]


def test_unapproved_host_rejected():
    assert Client(HTTP_HOST="localhost").get("/", HTTP_HOST="untrusted.example").status_code == 400
