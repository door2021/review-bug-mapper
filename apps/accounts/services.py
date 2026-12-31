"""Write operations for user management."""

from apps.accounts.models import User


def create_user(*, email: str, password: str, full_name: str) -> User:
    """Create a new user account."""
    return User.objects.create_user(
        email=email.lower(),
        password=password,
        full_name=full_name,
    )
