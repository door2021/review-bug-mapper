"""Admin configuration for the catalog app."""

from django.contrib import admin

from apps.catalog.models import App


@admin.register(App)
class AppAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    """Admin for App model."""

    list_display = ("display_name", "package_name", "store", "workspace", "created_at")
    list_filter = ("store", "workspace")
    search_fields = ("package_name", "display_name")
    autocomplete_fields = ["workspace", "created_by"]
