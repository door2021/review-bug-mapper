"""Tests for ImportBatch and Review models."""

import pytest
from django.db import IntegrityError

from apps.catalog.models import App
from apps.reviews.models import (
    ImportBatch,
    ImportSource,
    ImportStatus,
    PrefilterResult,
    Review,
)
from apps.workspaces.models import Workspace


@pytest.fixture
def workspace() -> Workspace:
    """Create a test workspace."""
    return Workspace.objects.create(name="Test Workspace", slug="test-workspace")


@pytest.fixture
def app(workspace: Workspace) -> App:
    """Create a test app."""
    return App.objects.create(
        workspace=workspace,
        package_name="com.example.app",
        display_name="Example App",
    )


@pytest.fixture
def import_batch(workspace: Workspace, app: App) -> ImportBatch:
    """Create a test import batch."""
    return ImportBatch.objects.create(
        workspace=workspace,
        app=app,
        source=ImportSource.PASTE,
    )


@pytest.mark.django_db
class TestImportBatchModel:
    """Tests for ImportBatch creation and defaults."""

    def test_import_batch_create(self, workspace: Workspace, app: App) -> None:
        """ImportBatch is created with defaults."""
        batch = ImportBatch.objects.create(
            workspace=workspace,
            app=app,
            source=ImportSource.SYNC,
        )

        assert batch.workspace == workspace
        assert batch.app == app
        assert batch.source == ImportSource.SYNC
        assert batch.status == ImportStatus.PENDING

    def test_import_batch_counts_default_zero(self, workspace: Workspace, app: App) -> None:
        """All count fields start at zero."""
        batch = ImportBatch.objects.create(
            workspace=workspace,
            app=app,
            source=ImportSource.FILE,
        )

        assert batch.received_count == 0
        assert batch.accepted_count == 0
        assert batch.duplicate_count == 0
        assert batch.rejected_count == 0

    def test_import_batch_str(self, import_batch: ImportBatch) -> None:
        """ImportBatch string shows source, app, and timestamp."""
        result = str(import_batch)

        assert "paste" in result
        assert "Example App" in result


@pytest.mark.django_db
class TestReviewModel:
    """Tests for Review creation and constraints."""

    def test_review_create(self, import_batch: ImportBatch) -> None:
        """Review is created with required fields."""
        review = Review.objects.create(
            workspace=import_batch.workspace,
            app=import_batch.app,
            import_batch=import_batch,
            text="This app is great!",
            dedup_hash="abc123",
        )

        assert review.text == "This app is great!"
        assert review.prefilter_result == PrefilterResult.PENDING
        assert review.billable is False

    def test_review_store_id_unique_constraint(self, import_batch: ImportBatch) -> None:
        """Duplicate store_review_id in same workspace+app fails."""
        Review.objects.create(
            workspace=import_batch.workspace,
            app=import_batch.app,
            import_batch=import_batch,
            text="First review",
            store_review_id="store-123",
            dedup_hash="hash1",
        )

        with pytest.raises(IntegrityError):
            Review.objects.create(
                workspace=import_batch.workspace,
                app=import_batch.app,
                import_batch=import_batch,
                text="Second review",
                store_review_id="store-123",
                dedup_hash="hash2",
            )

    def test_review_empty_store_id_allowed_multiple(self, import_batch: ImportBatch) -> None:
        """Multiple reviews with empty store_review_id are allowed."""
        Review.objects.create(
            workspace=import_batch.workspace,
            app=import_batch.app,
            import_batch=import_batch,
            text="First pasted review",
            store_review_id="",
            dedup_hash="hash1",
        )
        Review.objects.create(
            workspace=import_batch.workspace,
            app=import_batch.app,
            import_batch=import_batch,
            text="Second pasted review",
            store_review_id="",
            dedup_hash="hash2",
        )

        assert Review.objects.filter(store_review_id="").count() == 2

    def test_review_same_store_id_different_workspaces(self) -> None:
        """Same store_review_id allowed in different workspaces."""
        ws1 = Workspace.objects.create(name="WS1", slug="ws1")
        ws2 = Workspace.objects.create(name="WS2", slug="ws2")
        app1 = App.objects.create(workspace=ws1, package_name="com.app", display_name="App")
        app2 = App.objects.create(workspace=ws2, package_name="com.app", display_name="App")
        batch1 = ImportBatch.objects.create(workspace=ws1, app=app1, source=ImportSource.SYNC)
        batch2 = ImportBatch.objects.create(workspace=ws2, app=app2, source=ImportSource.SYNC)

        r1 = Review.objects.create(
            workspace=ws1,
            app=app1,
            import_batch=batch1,
            text="Review",
            store_review_id="same-id",
            dedup_hash="h1",
        )
        r2 = Review.objects.create(
            workspace=ws2,
            app=app2,
            import_batch=batch2,
            text="Review",
            store_review_id="same-id",
            dedup_hash="h2",
        )

        assert r1.store_review_id == r2.store_review_id
        assert r1.workspace != r2.workspace

    def test_review_dedup_hash_different_workspaces(self) -> None:
        """Same dedup_hash allowed in different workspaces."""
        ws1 = Workspace.objects.create(name="WS1", slug="ws1")
        ws2 = Workspace.objects.create(name="WS2", slug="ws2")
        app1 = App.objects.create(workspace=ws1, package_name="com.app", display_name="App")
        app2 = App.objects.create(workspace=ws2, package_name="com.app", display_name="App")
        batch1 = ImportBatch.objects.create(workspace=ws1, app=app1, source=ImportSource.PASTE)
        batch2 = ImportBatch.objects.create(workspace=ws2, app=app2, source=ImportSource.PASTE)

        r1 = Review.objects.create(
            workspace=ws1,
            app=app1,
            import_batch=batch1,
            text="Same review text",
            dedup_hash="same-hash",
        )
        r2 = Review.objects.create(
            workspace=ws2,
            app=app2,
            import_batch=batch2,
            text="Same review text",
            dedup_hash="same-hash",
        )

        assert r1.dedup_hash == r2.dedup_hash
        assert r1.workspace != r2.workspace

    def test_review_rating_validation(self, import_batch: ImportBatch) -> None:
        """Rating accepts values 1-5."""
        for rating in [1, 2, 3, 4, 5]:
            review = Review(
                workspace=import_batch.workspace,
                app=import_batch.app,
                import_batch=import_batch,
                text=f"Rating {rating}",
                rating=rating,
                dedup_hash=f"hash-{rating}",
            )
            review.full_clean()

    def test_review_str(self, import_batch: ImportBatch) -> None:
        """Review string shows text preview."""
        review = Review.objects.create(
            workspace=import_batch.workspace,
            app=import_batch.app,
            import_batch=import_batch,
            text="Short text",
            dedup_hash="hash",
        )

        assert str(review) == "Review: Short text"

    def test_review_str_truncates_long_text(self, import_batch: ImportBatch) -> None:
        """Review string truncates long text to 50 chars."""
        long_text = "A" * 100
        review = Review.objects.create(
            workspace=import_batch.workspace,
            app=import_batch.app,
            import_batch=import_batch,
            text=long_text,
            dedup_hash="hash",
        )

        assert str(review) == "Review: " + "A" * 50 + "..."
