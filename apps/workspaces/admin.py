"""Admin configuration for the workspaces app."""

from django.contrib import admin

from apps.workspaces.models import Membership, Workspace


class MembershipInline(admin.TabularInline):  # type: ignore[type-arg]
    """Inline editor for workspace memberships."""

    model = Membership
    extra = 1
    autocomplete_fields = ["user", "invited_by"]


@admin.register(Workspace)
class WorkspaceAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    """Admin for Workspace model."""

    list_display = ("name", "slug", "plan_tier", "created_at")
    list_filter = ("plan_tier",)
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [MembershipInline]


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    """Admin for Membership model."""

    list_display = ("user", "workspace", "role", "joined_at")
    list_filter = ("role", "workspace")
    search_fields = ("user__email", "workspace__name")
    autocomplete_fields = ["user", "workspace", "invited_by"]
