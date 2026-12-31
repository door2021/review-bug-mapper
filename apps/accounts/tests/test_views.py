"""Tests for authentication views."""

import pytest
from django.test import Client
from django.urls import reverse

from apps.accounts.models import User

pytestmark = pytest.mark.django_db


class TestLoginView:
    def test_login_page_renders(self, client: Client) -> None:
        response = client.get(reverse("accounts:login"))
        assert response.status_code == 200
        assert b"Log in" in response.content

    def test_login_valid_credentials(self, client: Client) -> None:
        User.objects.create_user(email="test@example.com", password="testpass123")

        response = client.post(
            reverse("accounts:login"),
            {"email": "test@example.com", "password": "testpass123"},
        )
        assert response.status_code == 302
        assert response.url == reverse("workspaces:select")  # type: ignore[attr-defined]

    def test_login_invalid_password(self, client: Client) -> None:
        User.objects.create_user(email="test@example.com", password="testpass123")

        response = client.post(
            reverse("accounts:login"),
            {"email": "test@example.com", "password": "wrongpass"},
        )
        assert response.status_code == 200
        assert b"Invalid email or password" in response.content

    def test_login_nonexistent_user(self, client: Client) -> None:
        response = client.post(
            reverse("accounts:login"),
            {"email": "nobody@example.com", "password": "testpass123"},
        )
        assert response.status_code == 200
        assert b"Invalid email or password" in response.content

    def test_login_redirects_authenticated_user(self, client: Client) -> None:
        user = User.objects.create_user(email="test@example.com", password="testpass123")
        client.force_login(user)

        response = client.get(reverse("accounts:login"))
        assert response.status_code == 302
        assert response.url == reverse("workspaces:select")  # type: ignore[attr-defined]


class TestLogoutView:
    def test_logout_clears_session(self, client: Client) -> None:
        user = User.objects.create_user(email="test@example.com", password="testpass123")
        client.force_login(user)

        response = client.get(reverse("accounts:logout"))
        assert response.status_code == 302
        assert response.url == reverse("core:home")  # type: ignore[attr-defined]

        response = client.get(reverse("accounts:login"))
        assert response.status_code == 200


class TestSignupView:
    def test_signup_page_renders(self, client: Client) -> None:
        response = client.get(reverse("accounts:signup"))
        assert response.status_code == 200
        assert b"Create an account" in response.content

    def test_signup_creates_user(self, client: Client) -> None:
        response = client.post(
            reverse("accounts:signup"),
            {
                "email": "new@example.com",
                "full_name": "New User",
                "password": "testpass123",
                "password_confirm": "testpass123",
            },
        )
        assert response.status_code == 302
        assert response.url == reverse("workspaces:create")  # type: ignore[attr-defined]

        user = User.objects.get(email="new@example.com")
        assert user.full_name == "New User"

    def test_signup_password_mismatch(self, client: Client) -> None:
        response = client.post(
            reverse("accounts:signup"),
            {
                "email": "new@example.com",
                "full_name": "New User",
                "password": "testpass123",
                "password_confirm": "differentpass",
            },
        )
        assert response.status_code == 200
        assert b"Passwords do not match" in response.content

    def test_signup_duplicate_email(self, client: Client) -> None:
        User.objects.create_user(email="existing@example.com", password="testpass123")

        response = client.post(
            reverse("accounts:signup"),
            {
                "email": "existing@example.com",
                "full_name": "New User",
                "password": "testpass123",
                "password_confirm": "testpass123",
            },
        )
        assert response.status_code == 200
        assert b"An account with this email already exists" in response.content

    def test_signup_redirects_authenticated_user(self, client: Client) -> None:
        user = User.objects.create_user(email="test@example.com", password="testpass123")
        client.force_login(user)

        response = client.get(reverse("accounts:signup"))
        assert response.status_code == 302
        assert response.url == reverse("workspaces:select")  # type: ignore[attr-defined]
