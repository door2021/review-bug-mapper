"""Workspace and membership models for multi-tenant isolation."""

from django.conf import settings
from django.db import models


class PlanTier(models.TextChoices):
    """Subscription tiers from business architecture."""

    FREE = "free"
    STARTER = "starter"
    GROWTH = "growth"
    ENTERPRISE = "enterprise"


class Workspace(models.Model):
    """Tenant that owns all business data."""

    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    plan_tier = models.CharField(
        max_length=20,
        choices=PlanTier.choices,
        default=PlanTier.FREE,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "workspace"
        verbose_name_plural = "workspaces"

    def __str__(self) -> str:
        return self.name


class Role(models.TextChoices):
    """Membership roles within a workspace."""

    ADMIN = "admin"
    PM = "pm"
    QA = "qa"
    VIEWER = "viewer"


class Membership(models.Model):
    """Links a user to a workspace with a specific role."""

    workspace = models.ForeignKey(
        Workspace,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    role = models.CharField(max_length=20, choices=Role.choices)
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="invitations_sent",
    )
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "membership"
        verbose_name_plural = "memberships"
        constraints = [
            models.UniqueConstraint(
                fields=["workspace", "user"],
                name="unique_workspace_member",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.user} in {self.workspace} as {self.role}"
