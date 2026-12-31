"""App registration for the workspaces app."""

from django.apps import AppConfig


class WorkspacesConfig(AppConfig):
    """Multi-tenant isolation through workspaces and memberships."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.workspaces"
    label = "workspaces"
