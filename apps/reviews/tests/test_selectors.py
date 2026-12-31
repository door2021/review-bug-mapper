"""Tests for reviews selectors."""

import pytest

from apps.catalog.models import App
from apps.reviews.models import ImportBatch, ImportSource, PrefilterResult, Review
from apps.reviews.selectors import (
    check_duplicate_by_hash,
    get_batch_by_id,
    get_import_batches,
    get_review_by_id,
    get_review_counts_by_prefilter,
    get_reviews_for_app,
    get_reviews_for_batch,
)
from apps.workspaces.models import Workspace


@pytest.fixture
def workspace() -> Workspace:
    """Create a test workspace."""
    return Workspace.objects.create(name="Test Workspace", slug="test")


@pytest.fixture
def other_workspace() -> Workspace:
    """Create another test workspace."""
    return Workspace.objects.create(name="Other Workspace", slug="other")


@pytest.fixture
def app(workspace: Workspace) -> App:
    """Create a test app."""
    return App.objects.create(
        workspace=workspace,
        package_name="com.example.app",
        display_name="Example App",
    )


@pytest.fixture
def other_app(workspace: Workspace) -> App:
    """Create another test app in same workspace."""
    return App.objects.create(
        workspace=workspace,
        package_name="com.example.other",
        display_name="Other App",
    )


@pytest.fixture
def batch(workspace: Workspace, app: App) -> ImportBatch:
    """Create a test import batch."""
    return ImportBatch.objects.create(
        workspace=workspace,
        app=app,
        source=ImportSource.PASTE,
    )


@pytest.fixture
def review(batch: ImportBatch) -> Review:
    """Create a test review."""
    return Review.objects.create(
        workspace=batch.workspace,
        app=batch.app,
        import_batch=batch,
        text="Test review text",
        text_normalized="test review text",
        dedup_hash="unique-hash-1",
        prefilter_result=PrefilterResult.PASSED,
    )


@pytest.mark.django_db
class TestGetImportBatches:
    """Tests for get_import_batches selector."""

    def test_returns_workspace_batches(self, workspace: Workspace, batch: ImportBatch) -> None:
        """Returns batches belonging to workspace."""
        batches = get_import_batches(workspace=workspace)

        assert batch in batches

    def test_excludes_other_workspace_batches(
        self, workspace: Workspace, other_workspace: Workspace, batch: ImportBatch
    ) -> None:
        """Batches from other workspaces are excluded."""
        other_app = App.objects.create(
            workspace=other_workspace,
            package_name="com.other.app",
            display_name="Other App",
        )
        other_batch = ImportBatch.objects.create(
            workspace=other_workspace,
            app=other_app,
            source=ImportSource.PASTE,
        )

        batches = get_import_batches(workspace=workspace)

        assert batch in batches
        assert other_batch not in batches

    def test_filters_by_app(
        self, workspace: Workspace, app: App, other_app: App, batch: ImportBatch
    ) -> None:
        """When app provided, only returns batches for that app."""
        other_batch = ImportBatch.objects.create(
            workspace=workspace,
            app=other_app,
            source=ImportSource.FILE,
        )

        batches = get_import_batches(workspace=workspace, app=app)

        assert batch in batches
        assert other_batch not in batches


@pytest.mark.django_db
class TestGetBatchById:
    """Tests for get_batch_by_id selector."""

    def test_returns_batch_when_exists(self, workspace: Workspace, batch: ImportBatch) -> None:
        """Returns batch when ID matches in workspace."""
        result = get_batch_by_id(workspace=workspace, batch_id=batch.id)

        assert result == batch

    def test_returns_none_for_wrong_workspace(
        self, other_workspace: Workspace, batch: ImportBatch
    ) -> None:
        """Returns None when batch exists but in different workspace."""
        result = get_batch_by_id(workspace=other_workspace, batch_id=batch.id)

        assert result is None


@pytest.mark.django_db
class TestGetReviewsForApp:
    """Tests for get_reviews_for_app selector."""

    def test_returns_app_reviews(self, workspace: Workspace, app: App, review: Review) -> None:
        """Returns reviews belonging to app."""
        reviews = get_reviews_for_app(workspace=workspace, app=app)

        assert review in reviews

    def test_excludes_other_app_reviews(
        self, workspace: Workspace, app: App, other_app: App, batch: ImportBatch
    ) -> None:
        """Reviews from other apps are excluded."""
        other_batch = ImportBatch.objects.create(
            workspace=workspace,
            app=other_app,
            source=ImportSource.PASTE,
        )
        this_review = Review.objects.create(
            workspace=workspace,
            app=app,
            import_batch=batch,
            text="This app review",
            dedup_hash="hash1",
        )
        other_review = Review.objects.create(
            workspace=workspace,
            app=other_app,
            import_batch=other_batch,
            text="Other app review",
            dedup_hash="hash2",
        )

        reviews = get_reviews_for_app(workspace=workspace, app=app)

        assert this_review in reviews
        assert other_review not in reviews


@pytest.mark.django_db
class TestGetReviewsForBatch:
    """Tests for get_reviews_for_batch selector."""

    def test_returns_batch_reviews(self, batch: ImportBatch, review: Review) -> None:
        """Returns reviews belonging to batch."""
        reviews = get_reviews_for_batch(batch=batch)

        assert review in reviews


@pytest.mark.django_db
class TestGetReviewById:
    """Tests for get_review_by_id selector."""

    def test_returns_review_when_exists(self, workspace: Workspace, review: Review) -> None:
        """Returns review when ID matches in workspace."""
        result = get_review_by_id(workspace=workspace, review_id=review.id)

        assert result == review

    def test_returns_none_for_wrong_workspace(
        self, other_workspace: Workspace, review: Review
    ) -> None:
        """Returns None when review exists but in different workspace."""
        result = get_review_by_id(workspace=other_workspace, review_id=review.id)

        assert result is None


@pytest.mark.django_db
class TestCheckDuplicateByHash:
    """Tests for check_duplicate_by_hash selector."""

    def test_returns_true_when_exists(self, workspace: Workspace, app: App, review: Review) -> None:
        """Returns True when hash exists in workspace+app."""
        result = check_duplicate_by_hash(workspace=workspace, app=app, dedup_hash=review.dedup_hash)

        assert result is True

    def test_returns_false_when_not_exists(self, workspace: Workspace, app: App) -> None:
        """Returns False when hash does not exist."""
        result = check_duplicate_by_hash(
            workspace=workspace, app=app, dedup_hash="nonexistent-hash"
        )

        assert result is False

    def test_returns_false_for_different_workspace(
        self, workspace: Workspace, other_workspace: Workspace, app: App, review: Review
    ) -> None:
        """Same hash in different workspace is not a duplicate."""
        other_app = App.objects.create(
            workspace=other_workspace,
            package_name=app.package_name,
            display_name=app.display_name,
        )

        result = check_duplicate_by_hash(
            workspace=other_workspace, app=other_app, dedup_hash=review.dedup_hash
        )

        assert result is False

    def test_returns_false_for_different_app(
        self, workspace: Workspace, app: App, other_app: App, review: Review
    ) -> None:
        """Same hash in different app is not a duplicate."""
        result = check_duplicate_by_hash(
            workspace=workspace, app=other_app, dedup_hash=review.dedup_hash
        )

        assert result is False


@pytest.mark.django_db
class TestGetReviewCountsByPrefilter:
    """Tests for get_review_counts_by_prefilter selector."""

    def test_counts_by_result(self, workspace: Workspace, app: App, batch: ImportBatch) -> None:
        """Returns counts grouped by prefilter_result."""
        Review.objects.create(
            workspace=workspace,
            app=app,
            import_batch=batch,
            text="Passed review one",
            dedup_hash="h1",
            prefilter_result=PrefilterResult.PASSED,
        )
        Review.objects.create(
            workspace=workspace,
            app=app,
            import_batch=batch,
            text="Passed review two",
            dedup_hash="h2",
            prefilter_result=PrefilterResult.PASSED,
        )
        Review.objects.create(
            workspace=workspace,
            app=app,
            import_batch=batch,
            text="short",
            dedup_hash="h3",
            prefilter_result=PrefilterResult.TOO_SHORT,
        )
        Review.objects.create(
            workspace=workspace,
            app=app,
            import_batch=batch,
            text="",
            dedup_hash="h4",
            prefilter_result=PrefilterResult.EMPTY,
        )

        counts = get_review_counts_by_prefilter(workspace=workspace, app=app)

        assert counts[PrefilterResult.PASSED] == 2
        assert counts[PrefilterResult.TOO_SHORT] == 1
        assert counts[PrefilterResult.EMPTY] == 1

    def test_returns_empty_dict_for_no_reviews(self, workspace: Workspace, app: App) -> None:
        """Returns empty dict when no reviews exist."""
        counts = get_review_counts_by_prefilter(workspace=workspace, app=app)

        assert counts == {}
