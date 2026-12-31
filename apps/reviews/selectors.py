"""Read operations for review and import batch queries."""

from django.db.models import Count, QuerySet

from apps.catalog.models import App
from apps.reviews.models import ImportBatch, Review
from apps.workspaces.models import Workspace


def get_import_batches(*, workspace: Workspace, app: App | None = None) -> QuerySet[ImportBatch]:
    """Import batches for workspace, optionally filtered by app."""
    qs = ImportBatch.objects.filter(workspace=workspace)
    if app is not None:
        qs = qs.filter(app=app)
    return qs.order_by("-created_at")


def get_batch_by_id(*, workspace: Workspace, batch_id: int) -> ImportBatch | None:
    """Workspace-scoped lookup by primary key."""
    return ImportBatch.objects.filter(workspace=workspace, id=batch_id).first()


def get_reviews_for_app(*, workspace: Workspace, app: App) -> QuerySet[Review]:
    """All reviews for an app in workspace."""
    return Review.objects.filter(workspace=workspace, app=app).order_by("-created_at")


def get_reviews_for_batch(*, batch: ImportBatch) -> QuerySet[Review]:
    """All reviews in an import batch."""
    return Review.objects.filter(import_batch=batch).order_by("-created_at")


def get_review_by_id(*, workspace: Workspace, review_id: int) -> Review | None:
    """Workspace-scoped lookup by primary key."""
    return Review.objects.filter(workspace=workspace, id=review_id).first()


def check_duplicate_by_hash(*, workspace: Workspace, app: App, dedup_hash: str) -> bool:
    """Check if review with this hash already exists (for BR-04)."""
    return Review.objects.filter(workspace=workspace, app=app, dedup_hash=dedup_hash).exists()


def get_review_counts_by_prefilter(*, workspace: Workspace, app: App) -> dict[str, int]:
    """Count reviews grouped by prefilter_result."""
    counts = (
        Review.objects.filter(workspace=workspace, app=app)
        .values("prefilter_result")
        .annotate(count=Count("id"))
    )
    return {item["prefilter_result"]: item["count"] for item in counts}
