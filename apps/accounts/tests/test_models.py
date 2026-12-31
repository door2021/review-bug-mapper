"""Tests for the User model."""

import pytest
from django.db import IntegrityError

from apps.accounts.models import User


@pytest.mark.django_db
class TestUserModel:
    """Tests for User creation and constraints."""

    def test_user_create_with_email(self) -> None:
        """User is created with email as the identifier."""
        user = User.objects.create_user(
            email="test@example.com",
            password="testpass123",
            full_name="Test User",
        )

        assert user.email == "test@example.com"
        assert user.full_name == "Test User"
        assert user.is_active is True
        assert user.is_staff is False
        assert user.check_password("testpass123")

    def test_user_create_normalizes_email(self) -> None:
        """Email domain is lowercased on creation."""
        user = User.objects.create_user(
            email="Test@EXAMPLE.COM",
            password="testpass123",
        )

        assert user.email == "Test@example.com"

    def test_user_create_requires_email(self) -> None:
        """Creating user without email raises ValueError."""
        with pytest.raises(ValueError, match="Email is required"):
            User.objects.create_user(email="", password="testpass123")

    def test_user_email_unique(self) -> None:
        """Duplicate email raises IntegrityError."""
        User.objects.create_user(email="dupe@example.com", password="pass1")

        with pytest.raises(IntegrityError):
            User.objects.create_user(email="dupe@example.com", password="pass2")

    def test_superuser_creation(self) -> None:
        """Superuser has is_staff and is_superuser set to True."""
        user = User.objects.create_superuser(
            email="admin@example.com",
            password="adminpass123",
        )

        assert user.is_staff is True
        assert user.is_superuser is True

    def test_superuser_requires_is_staff(self) -> None:
        """Superuser with is_staff=False raises ValueError."""
        with pytest.raises(ValueError, match="is_staff=True"):
            User.objects.create_superuser(
                email="admin@example.com",
                password="adminpass123",
                is_staff=False,
            )

    def test_superuser_requires_is_superuser(self) -> None:
        """Superuser with is_superuser=False raises ValueError."""
        with pytest.raises(ValueError, match="is_superuser=True"):
            User.objects.create_superuser(
                email="admin@example.com",
                password="adminpass123",
                is_superuser=False,
            )

    def test_user_str(self) -> None:
        """User string representation is the email."""
        user = User.objects.create_user(email="str@example.com", password="pass")

        assert str(user) == "str@example.com"
