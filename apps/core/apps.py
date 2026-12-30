"""App registration: Django finds this class through INSTALLED_APPS ("apps.core")."""

from django.apps import AppConfig


class CoreConfig(AppConfig):
    """Shared, cross-cutting pieces: health checks, the home page, base tasks."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.core"
    label = "core"
