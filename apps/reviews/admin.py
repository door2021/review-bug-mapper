"""Admin configuration for the reviews app."""

from django.contrib import admin

from apps.reviews.models import ImportBatch, Review


@admin.register(ImportBatch)
class ImportBatchAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    """Admin for ImportBatch model."""

    list_display = (
        "id",
        "app",
        "source",
        "status",
        "received_count",
        "accepted_count",
        "duplicate_count",
        "rejected_count",
        "created_at",
    )
    list_filter = ("status", "source", "workspace")
    search_fields = ("app__display_name", "file_name")
    autocomplete_fields = ["workspace", "app", "created_by"]
    readonly_fields = ("created_at",)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    """Admin for Review model."""

    list_display = (
        "id",
        "app",
        "rating",
        "prefilter_result",
        "billable",
        "created_at",
    )
    list_filter = ("prefilter_result", "billable", "workspace", "app")
    search_fields = ("text", "store_review_id")
    autocomplete_fields = ["workspace", "app", "import_batch"]
    readonly_fields = ("created_at", "dedup_hash")
