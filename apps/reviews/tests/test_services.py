"""Tests for reviews services."""

from datetime import UTC, datetime

import pytest

from apps.catalog.models import App
from apps.reviews.models import (
    ImportBatch,
    ImportSource,
    ImportStatus,
    PrefilterResult,
    Review,
)
from apps.reviews.services import (
    add_review_to_batch,
    complete_import_batch,
    compute_dedup_hash,
    create_import_batch,
    fail_import_batch,
    normalize_text,
    prefilter_review,
)
from apps.workspaces.models import Workspace


@pytest.fixture
def workspace() -> Workspace:
    """Create a test workspace."""
    return Workspace.objects.create(name="Test Workspace", slug="test")


@pytest.fixture
def app(workspace: Workspace) -> App:
    """Create a test app."""
    return App.objects.create(
        workspace=workspace,
        package_name="com.example.app",
        display_name="Example App",
    )


@pytest.fixture
def batch(workspace: Workspace, app: App) -> ImportBatch:
    """Create a test import batch."""
    return ImportBatch.objects.create(
        workspace=workspace,
        app=app,
        source=ImportSource.PASTE,
        status=ImportStatus.PROCESSING,
    )


@pytest.mark.django_db
class TestNormalizeText:
    """Tests for normalize_text function."""

    def test_lowercases(self) -> None:
        """Text is converted to lowercase."""
        assert normalize_text("HELLO WORLD") == "hello world"

    def test_collapses_whitespace(self) -> None:
        """Multiple spaces become single space."""
        assert normalize_text("hello    world") == "hello world"

    def test_strips_leading_trailing(self) -> None:
        """Leading and trailing whitespace is removed."""
        assert normalize_text("  hello world  ") == "hello world"

    def test_handles_newlines_tabs(self) -> None:
        """Newlines and tabs become single space."""
        assert normalize_text("hello\n\tworld") == "hello world"

    def test_empty_string(self) -> None:
        """Empty string returns empty."""
        assert normalize_text("") == ""

    def test_whitespace_only(self) -> None:
        """Whitespace only returns empty."""
        assert normalize_text("   \n\t  ") == ""


@pytest.mark.django_db
class TestComputeDedupHash:
    """Tests for compute_dedup_hash function."""

    def test_deterministic(self) -> None:
        """Same input produces same hash."""
        hash1 = compute_dedup_hash("hello world", None)
        hash2 = compute_dedup_hash("hello world", None)

        assert hash1 == hash2

    def test_different_text_different_hash(self) -> None:
        """Different text produces different hash."""
        hash1 = compute_dedup_hash("hello world", None)
        hash2 = compute_dedup_hash("goodbye world", None)

        assert hash1 != hash2

    def test_different_dates_different_hash(self) -> None:
        """Different dates produce different hash."""
        date1 = datetime(2024, 1, 1, tzinfo=UTC)
        date2 = datetime(2024, 1, 2, tzinfo=UTC)
        hash1 = compute_dedup_hash("hello world", date1)
        hash2 = compute_dedup_hash("hello world", date2)

        assert hash1 != hash2

    def test_none_date_vs_date(self) -> None:
        """None date produces different hash than actual date."""
        date = datetime(2024, 1, 1, tzinfo=UTC)
        hash1 = compute_dedup_hash("hello world", None)
        hash2 = compute_dedup_hash("hello world", date)

        assert hash1 != hash2

    def test_hash_is_64_chars(self) -> None:
        """SHA-256 produces 64 character hex string."""
        hash_value = compute_dedup_hash("test", None)

        assert len(hash_value) == 64


@pytest.mark.django_db
class TestPrefilterReview:
    """Tests for prefilter_review function."""

    def test_empty_text_returns_empty(self, batch: ImportBatch) -> None:
        """Empty normalized text returns EMPTY."""
        review = Review.objects.create(
            workspace=batch.workspace,
            app=batch.app,
            import_batch=batch,
            text="",
            text_normalized="",
            dedup_hash="hash1",
        )

        result = prefilter_review(review=review, check_duplicate=False)

        assert result == PrefilterResult.EMPTY
        review.refresh_from_db()
        assert review.prefilter_result == PrefilterResult.EMPTY

    def test_too_short_returns_too_short(self, batch: ImportBatch) -> None:
        """Text under 10 chars returns TOO_SHORT."""
        review = Review.objects.create(
            workspace=batch.workspace,
            app=batch.app,
            import_batch=batch,
            text="short",
            text_normalized="short",
            dedup_hash="hash2",
        )

        result = prefilter_review(review=review, check_duplicate=False)

        assert result == PrefilterResult.TOO_SHORT

    def test_emoji_only_returns_emoji_only(self, batch: ImportBatch) -> None:
        """Only emojis returns EMOJI_ONLY."""
        review = Review.objects.create(
            workspace=batch.workspace,
            app=batch.app,
            import_batch=batch,
            text="😀😁😂🤣",
            text_normalized="😀😁😂🤣",
            dedup_hash="hash3",
        )

        result = prefilter_review(review=review, check_duplicate=False)

        assert result == PrefilterResult.EMOJI_ONLY

    def test_emoji_with_punctuation_returns_emoji_only(self, batch: ImportBatch) -> None:
        """Emojis with punctuation only still returns EMOJI_ONLY."""
        review = Review.objects.create(
            workspace=batch.workspace,
            app=batch.app,
            import_batch=batch,
            text="😀! 😁? 😂...",
            text_normalized="😀! 😁? 😂...",
            dedup_hash="hash4",
        )

        result = prefilter_review(review=review, check_duplicate=False)

        assert result == PrefilterResult.EMOJI_ONLY

    def test_duplicate_returns_duplicate(self, batch: ImportBatch) -> None:
        """Existing hash returns DUPLICATE."""
        Review.objects.create(
            workspace=batch.workspace,
            app=batch.app,
            import_batch=batch,
            text="This is a duplicate review",
            text_normalized="this is a duplicate review",
            dedup_hash="duplicate-hash",
            prefilter_result=PrefilterResult.PASSED,
        )

        new_review = Review.objects.create(
            workspace=batch.workspace,
            app=batch.app,
            import_batch=batch,
            text="This is a duplicate review",
            text_normalized="this is a duplicate review",
            dedup_hash="duplicate-hash",
        )

        result = prefilter_review(review=new_review)

        assert result == PrefilterResult.DUPLICATE

    def test_valid_text_returns_passed(self, batch: ImportBatch) -> None:
        """Valid text returns PASSED."""
        review = Review.objects.create(
            workspace=batch.workspace,
            app=batch.app,
            import_batch=batch,
            text="This is a valid review text",
            text_normalized="this is a valid review text",
            dedup_hash="unique-hash",
        )

        result = prefilter_review(review=review, check_duplicate=False)

        assert result == PrefilterResult.PASSED


@pytest.mark.django_db
class TestCreateImportBatch:
    """Tests for create_import_batch function."""

    def test_creates_batch(self, workspace: Workspace, app: App) -> None:
        """Batch is created with correct attributes."""
        batch = create_import_batch(
            workspace=workspace,
            app=app,
            source=ImportSource.FILE,
            file_name="reviews.csv",
        )

        assert batch.workspace == workspace
        assert batch.app == app
        assert batch.source == ImportSource.FILE
        assert batch.file_name == "reviews.csv"
        assert batch.status == ImportStatus.PROCESSING

    def test_counts_start_at_zero(self, workspace: Workspace, app: App) -> None:
        """All count fields start at zero."""
        batch = create_import_batch(
            workspace=workspace,
            app=app,
            source=ImportSource.PASTE,
        )

        assert batch.received_count == 0
        assert batch.accepted_count == 0
        assert batch.duplicate_count == 0
        assert batch.rejected_count == 0


@pytest.mark.django_db
class TestAddReviewToBatch:
    """Tests for add_review_to_batch function."""

    def test_creates_review_with_normalization(self, batch: ImportBatch) -> None:
        """Review is created with normalized text and hash."""
        review = add_review_to_batch(
            batch=batch,
            text="  HELLO   WORLD  ",
        )

        assert review.text == "  HELLO   WORLD  "
        assert review.text_normalized == "hello world"
        assert len(review.dedup_hash) == 64

    def test_updates_received_count(self, batch: ImportBatch) -> None:
        """Batch received_count is incremented."""
        add_review_to_batch(batch=batch, text="This is a valid review")
        add_review_to_batch(batch=batch, text="Another valid review here")

        batch.refresh_from_db()
        assert batch.received_count == 2

    def test_updates_accepted_count_for_passed(self, batch: ImportBatch) -> None:
        """Batch accepted_count is incremented for PASSED reviews."""
        add_review_to_batch(batch=batch, text="This is a valid review")

        batch.refresh_from_db()
        assert batch.accepted_count == 1
        assert batch.rejected_count == 0

    def test_updates_rejected_count_for_too_short(self, batch: ImportBatch) -> None:
        """Batch rejected_count is incremented for TOO_SHORT reviews."""
        add_review_to_batch(batch=batch, text="short")

        batch.refresh_from_db()
        assert batch.accepted_count == 0
        assert batch.rejected_count == 1

    def test_updates_duplicate_count(self, batch: ImportBatch) -> None:
        """Batch duplicate_count is incremented for DUPLICATE reviews."""
        add_review_to_batch(batch=batch, text="This is a duplicate test")
        add_review_to_batch(batch=batch, text="This is a duplicate test")

        batch.refresh_from_db()
        assert batch.accepted_count == 1
        assert batch.duplicate_count == 1
        assert batch.received_count == 2

    def test_sets_optional_fields(self, batch: ImportBatch) -> None:
        """Optional fields are set correctly."""
        reviewed_at = datetime(2024, 1, 15, tzinfo=UTC)
        review = add_review_to_batch(
            batch=batch,
            text="This is a review with metadata",
            store_review_id="store-123",
            rating=4,
            reviewed_at=reviewed_at,
            app_version="1.2.3",
            device="Pixel 7",
        )

        assert review.store_review_id == "store-123"
        assert review.rating == 4
        assert review.reviewed_at == reviewed_at
        assert review.app_version == "1.2.3"
        assert review.device == "Pixel 7"


@pytest.mark.django_db
class TestCompleteImportBatch:
    """Tests for complete_import_batch function."""

    def test_marks_completed(self, batch: ImportBatch) -> None:
        """Batch status is set to COMPLETED."""
        result = complete_import_batch(batch=batch)

        assert result.status == ImportStatus.COMPLETED
        batch.refresh_from_db()
        assert batch.status == ImportStatus.COMPLETED


@pytest.mark.django_db
class TestFailImportBatch:
    """Tests for fail_import_batch function."""

    def test_marks_failed_with_error(self, batch: ImportBatch) -> None:
        """Batch status is set to FAILED with error message."""
        result = fail_import_batch(batch=batch, error_message="Parse error on line 5")

        assert result.status == ImportStatus.FAILED
        assert result.error_message == "Parse error on line 5"
        batch.refresh_from_db()
        assert batch.status == ImportStatus.FAILED
        assert batch.error_message == "Parse error on line 5"
