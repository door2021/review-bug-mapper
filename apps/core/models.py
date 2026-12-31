"""Base models for the application."""

from django.db import models


class WorkspaceScopedModel(models.Model):
    """Abstract base for models that belong to a workspace."""

    workspace = models.ForeignKey(
        "workspaces.Workspace",
        on_delete=models.CASCADE,
        related_name="%(app_label)s_%(class)ss",
    )

    class Meta:
        abstract = True
