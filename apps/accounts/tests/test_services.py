"""Tests for accounts services."""

import pytest

from apps.accounts.services import create_user

pytestmark = pytest.mark.django_db


class TestCreateUser:
    def test_creates_user_with_hashed_password(self) -> None:
        user = create_user(
            email="test@example.com",
            password="testpass123",
            full_name="Test User",
        )

        assert user.email == "test@example.com"
        assert user.full_name == "Test User"
        assert user.check_password("testpass123")
        assert not user.check_password("wrongpass")

    def test_normalizes_email_to_lowercase(self) -> None:
        user = create_user(
            email="Test@Example.COM",
            password="testpass123",
            full_name="Test User",
        )

        assert user.email == "test@example.com"
