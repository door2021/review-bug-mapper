"""App registration for the accounts app."""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Custom user model and authentication."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    label = "accounts"
