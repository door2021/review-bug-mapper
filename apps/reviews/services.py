"""Write operations for review intake and processing."""

import hashlib
import re
from datetime import datetime

from apps.accounts.models import User
from apps.catalog.models import App
from apps.reviews.models import (
    ImportBatch,
    ImportSource,
    ImportStatus,
    PrefilterResult,
    Review,
)
from apps.workspaces.models import Workspace

MIN_TEXT_LENGTH = 10
EMOJI_PATTERN = re.compile(
    r"^[\s\U0001F300-\U0001F9FF\U00002600-\U000027BF\U0001F600-\U0001F64F"
    r"\U0001F680-\U0001F6FF\U0001FA00-\U0001FAFF\U00002700-\U000027BF"
    r"!?.,;:'\"\-()]*$"
)


def normalize_text(text: str) -> str:
    """Lowercase, collapse whitespace, strip."""
    return " ".join(text.lower().split())


def compute_dedup_hash(text_normalized: str, reviewed_at: datetime | None) -> str:
    """SHA-256 of normalized text + date (or empty string if no date)."""
    date_str = reviewed_at.date().isoformat() if reviewed_at else ""
    content = f"{text_normalized}|{date_str}"
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _check_duplicate_exists(
    workspace: Workspace, app: App, dedup_hash: str, exclude_id: int | None = None
) -> bool:
    """Check if review with this hash already exists."""
    qs = Review.objects.filter(workspace=workspace, app=app, dedup_hash=dedup_hash)
    if exclude_id is not None:
        qs = qs.exclude(id=exclude_id)
    return qs.exists()


def _is_emoji_only(text_normalized: str) -> bool:
    """Check if text contains only emojis and punctuation."""
    return bool(EMOJI_PATTERN.match(text_normalized))


def prefilter_review(*, review: Review, check_duplicate: bool = True) -> PrefilterResult:
    """Apply rule-based prefilter. Updates review.prefilter_result."""
    if not review.text_normalized:
        result = PrefilterResult.EMPTY
    elif _is_emoji_only(review.text_normalized):
        result = PrefilterResult.EMOJI_ONLY
    elif len(review.text_normalized) < MIN_TEXT_LENGTH:
        result = PrefilterResult.TOO_SHORT
    elif check_duplicate and _check_duplicate_exists(
        review.workspace, review.app, review.dedup_hash, exclude_id=review.id
    ):
        result = PrefilterResult.DUPLICATE
    else:
        result = PrefilterResult.PASSED

    review.prefilter_result = result
    review.save(update_fields=["prefilter_result"])
    return result


def create_import_batch(
    *,
    workspace: Workspace,
    app: App,
    source: ImportSource,
    file_name: str = "",
    created_by: User | None = None,
) -> ImportBatch:
    """Start a new import batch."""
    return ImportBatch.objects.create(
        workspace=workspace,
        app=app,
        source=source,
        file_name=file_name,
        status=ImportStatus.PROCESSING,
        created_by=created_by,
    )


def add_review_to_batch(
    *,
    batch: ImportBatch,
    text: str,
    store_review_id: str = "",
    rating: int | None = None,
    reviewed_at: datetime | None = None,
    app_version: str = "",
    device: str = "",
) -> Review:
    """Create review, normalize, compute hash, run prefilter. Updates batch counts."""
    text_normalized = normalize_text(text)
    dedup_hash = compute_dedup_hash(text_normalized, reviewed_at)

    review = Review.objects.create(
        workspace=batch.workspace,
        app=batch.app,
        import_batch=batch,
        text=text,
        text_normalized=text_normalized,
        store_review_id=store_review_id,
        rating=rating,
        reviewed_at=reviewed_at,
        app_version=app_version,
        device=device,
        dedup_hash=dedup_hash,
    )

    batch.received_count += 1
    result = prefilter_review(review=review)

    if result == PrefilterResult.PASSED:
        batch.accepted_count += 1
    elif result == PrefilterResult.DUPLICATE:
        batch.duplicate_count += 1
    else:
        batch.rejected_count += 1

    batch.save(
        update_fields=[
            "received_count",
            "accepted_count",
            "duplicate_count",
            "rejected_count",
        ]
    )
    return review


def complete_import_batch(*, batch: ImportBatch) -> ImportBatch:
    """Mark batch as COMPLETED."""
    batch.status = ImportStatus.COMPLETED
    batch.save(update_fields=["status"])
    return batch


def fail_import_batch(*, batch: ImportBatch, error_message: str) -> ImportBatch:
    """Mark batch as FAILED with error."""
    batch.status = ImportStatus.FAILED
    batch.error_message = error_message
    batch.save(update_fields=["status", "error_message"])
    return batch
