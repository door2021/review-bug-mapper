"""Tests for reviews Celery tasks."""

import csv
from pathlib import Path
from tempfile import NamedTemporaryFile

import pytest

from apps.accounts.models import User
from apps.catalog.models import App
from apps.reviews.models import ImportBatch, ImportSource, ImportStatus, Review
from apps.reviews.tasks import process_file_import
from apps.workspaces.models import Membership, Role, Workspace

pytestmark = pytest.mark.django_db


@pytest.fixture
def user() -> User:
    return User.objects.create_user(email="test@example.com", password="testpass123")


@pytest.fixture
def workspace(user: User) -> Workspace:
    ws = Workspace.objects.create(name="Test Workspace", slug="test-workspace")
    Membership.objects.create(workspace=ws, user=user, role=Role.ADMIN)
    return ws


@pytest.fixture
def app(workspace: Workspace, user: User) -> App:
    return App.objects.create(
        workspace=workspace,
        package_name="com.example.app",
        display_name="Example App",
        created_by=user,
    )


@pytest.fixture
def batch(workspace: Workspace, app: App, user: User) -> ImportBatch:
    return ImportBatch.objects.create(
        workspace=workspace,
        app=app,
        source=ImportSource.FILE,
        status=ImportStatus.PROCESSING,
        created_by=user,
    )


class TestProcessFileImportCSV:
    def test_parses_csv_and_creates_reviews(self, batch: ImportBatch, workspace: Workspace) -> None:
        with NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            writer = csv.DictWriter(f, fieldnames=["review_text", "rating"])
            writer.writeheader()
            writer.writerow({"review_text": "Great app!", "rating": "5"})
            writer.writerow({"review_text": "Could be better", "rating": "3"})
            f.flush()
            path = Path(f.name)

        try:
            process_file_import(batch.id, str(path))
        finally:
            if path.exists():
                path.unlink()

        batch.refresh_from_db()
        assert batch.status == ImportStatus.COMPLETED
        assert batch.received_count == 2

        reviews = Review.objects.filter(import_batch=batch)
        assert reviews.count() == 2
        assert reviews.filter(rating=5).exists()

    def test_missing_column_fails_batch(self, batch: ImportBatch) -> None:
        with NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            writer = csv.DictWriter(f, fieldnames=["wrong_column"])
            writer.writeheader()
            writer.writerow({"wrong_column": "value"})
            f.flush()
            path = Path(f.name)

        try:
            process_file_import(batch.id, str(path))
        finally:
            if path.exists():
                path.unlink()

        batch.refresh_from_db()
        assert batch.status == ImportStatus.FAILED
        assert "review_text" in batch.error_message

    def test_empty_file_fails_batch(self, batch: ImportBatch) -> None:
        with NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("")
            f.flush()
            path = Path(f.name)

        try:
            process_file_import(batch.id, str(path))
        finally:
            if path.exists():
                path.unlink()

        batch.refresh_from_db()
        assert batch.status == ImportStatus.FAILED
        assert "empty" in batch.error_message.lower()

    def test_cleans_up_file_after_processing(self, batch: ImportBatch) -> None:
        with NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            writer = csv.DictWriter(f, fieldnames=["review_text"])
            writer.writeheader()
            writer.writerow({"review_text": "Test review"})
            f.flush()
            path = Path(f.name)

        process_file_import(batch.id, str(path))
        assert not path.exists()


class TestProcessFileImportXLSX:
    @pytest.fixture
    def xlsx_file(self) -> Path:
        openpyxl = pytest.importorskip("openpyxl")
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["review_text", "rating"])
        ws.append(["Excellent app!", 5])
        ws.append(["Needs work", 2])

        with NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            path = Path(f.name)
        wb.save(path)
        return path

    def test_parses_xlsx_and_creates_reviews(self, batch: ImportBatch, xlsx_file: Path) -> None:
        try:
            process_file_import(batch.id, str(xlsx_file))
        finally:
            if xlsx_file.exists():
                xlsx_file.unlink()

        batch.refresh_from_db()
        assert batch.status == ImportStatus.COMPLETED
        assert batch.received_count == 2

        reviews = Review.objects.filter(import_batch=batch)
        assert reviews.count() == 2
