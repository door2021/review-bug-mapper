"""Models for review intake and storage."""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from apps.core.models import WorkspaceScopedModel


class ImportSource(models.TextChoices):
    """How reviews were imported."""

    SYNC = "sync"
    PASTE = "paste"
    FILE = "file"


class ImportStatus(models.TextChoices):
    """Processing state of an import batch."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ImportBatch(WorkspaceScopedModel):
    """Audit trail for every intake event."""

    app = models.ForeignKey(
        "catalog.App",
        on_delete=models.CASCADE,
        related_name="import_batches",
    )
    source = models.CharField(max_length=20, choices=ImportSource.choices)
    file_name = models.CharField(max_length=255, blank=True)

    received_count = models.PositiveIntegerField(default=0)
    accepted_count = models.PositiveIntegerField(default=0)
    duplicate_count = models.PositiveIntegerField(default=0)
    rejected_count = models.PositiveIntegerField(default=0)

    status = models.CharField(
        max_length=20,
        choices=ImportStatus.choices,
        default=ImportStatus.PENDING,
    )
    error_message = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="import_batches",
    )

    class Meta:
        verbose_name = "import batch"
        verbose_name_plural = "import batches"

    def __str__(self) -> str:
        return f"{self.source} import for {self.app} at {self.created_at}"


class PrefilterResult(models.TextChoices):
    """Result of pre-model filtering."""

    PENDING = "pending"
    PASSED = "passed"
    EMPTY = "empty"
    TOO_SHORT = "too_short"
    EMOJI_ONLY = "emoji_only"
    DUPLICATE = "duplicate"


class Review(WorkspaceScopedModel):
    """One user review with text and metadata."""

    app = models.ForeignKey(
        "catalog.App",
        on_delete=models.CASCADE,
        related_name="reviews",
    )
    import_batch = models.ForeignKey(
        ImportBatch,
        on_delete=models.CASCADE,
        related_name="reviews",
    )

    store_review_id = models.CharField(max_length=200, blank=True)

    text = models.TextField()
    text_normalized = models.TextField(blank=True)
    text_masked = models.TextField(blank=True)

    rating = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    app_version = models.CharField(max_length=50, blank=True)
    device = models.CharField(max_length=100, blank=True)
    language = models.CharField(max_length=10, default="en")

    dedup_hash = models.CharField(max_length=64, db_index=True)

    prefilter_result = models.CharField(
        max_length=20,
        choices=PrefilterResult.choices,
        default=PrefilterResult.PENDING,
    )
    billable = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "review"
        verbose_name_plural = "reviews"
        constraints = [
            models.UniqueConstraint(
                fields=["workspace", "app", "store_review_id"],
                condition=Q(store_review_id__gt=""),
                name="unique_store_review_id",
            ),
        ]
        indexes = [
            models.Index(fields=["workspace", "app", "dedup_hash"]),
        ]

    def __str__(self) -> str:
        preview = self.text[:50] + "..." if len(self.text) > 50 else self.text
        return f"Review: {preview}"
