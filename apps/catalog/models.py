"""Models for tracked applications."""

from django.conf import settings
from django.db import models

from apps.core.models import WorkspaceScopedModel


class Store(models.TextChoices):
    """App store sources."""

    GOOGLE_PLAY = "google_play"
    # APP_STORE = "app_store"  # Phase 2


class App(WorkspaceScopedModel):
    """A Google Play or App Store application being tracked."""

    package_name = models.CharField(max_length=200)
    display_name = models.CharField(max_length=200)
    store = models.CharField(
        max_length=20,
        choices=Store.choices,
        default=Store.GOOGLE_PLAY,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="created_apps",
    )

    class Meta:
        verbose_name = "app"
        verbose_name_plural = "apps"
        constraints = [
            models.UniqueConstraint(
                fields=["workspace", "package_name"],
                name="unique_app_per_workspace",
            ),
        ]

    def __str__(self) -> str:
        return self.display_name
