"""Tests for reviews views."""

import pytest
from django.test import Client
from django.urls import reverse

from apps.accounts.models import User
from apps.catalog.models import App
from apps.reviews.models import ImportBatch, ImportSource, ImportStatus, PrefilterResult, Review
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
def authenticated_client(client: Client, user: User, workspace: Workspace) -> Client:
    client.force_login(user)
    session = client.session
    session["workspace_slug"] = workspace.slug
    session.save()
    return client


class TestImportPaste:
    def test_requires_workspace(self, client: Client, user: User) -> None:
        client.force_login(user)
        response = client.get(reverse("reviews:import-paste"))
        assert response.status_code == 302
        assert response.url == reverse("workspaces:select")  # type: ignore[attr-defined]

    def test_renders_form(self, authenticated_client: Client) -> None:
        response = authenticated_client.get(reverse("reviews:import-paste"))
        assert response.status_code == 200
        assert b"Paste reviews" in response.content

    def test_creates_batch_with_reviews(
        self, authenticated_client: Client, app: App, workspace: Workspace
    ) -> None:
        reviews_text = "This app is great!\nAnother review here"
        response = authenticated_client.post(
            reverse("reviews:import-paste"),
            {"app": app.id, "reviews_text": reviews_text},
        )

        assert response.status_code == 302
        batch = ImportBatch.objects.get(workspace=workspace)
        assert batch.source == ImportSource.PASTE
        assert batch.status == ImportStatus.COMPLETED
        assert batch.received_count == 2

    def test_prefilters_reviews(
        self, authenticated_client: Client, app: App, workspace: Workspace
    ) -> None:
        reviews_text = "Good app\n!!"
        authenticated_client.post(
            reverse("reviews:import-paste"),
            {"app": app.id, "reviews_text": reviews_text},
        )

        batch = ImportBatch.objects.get(workspace=workspace)
        reviews = Review.objects.filter(import_batch=batch)
        assert reviews.filter(prefilter_result=PrefilterResult.TOO_SHORT).count() == 1
        assert reviews.filter(prefilter_result=PrefilterResult.EMOJI_ONLY).count() == 1


class TestBatchList:
    def test_shows_batches(
        self, authenticated_client: Client, workspace: Workspace, app: App, user: User
    ) -> None:
        ImportBatch.objects.create(
            workspace=workspace,
            app=app,
            source=ImportSource.PASTE,
            status=ImportStatus.COMPLETED,
            created_by=user,
        )

        response = authenticated_client.get(reverse("reviews:batch-list"))
        assert response.status_code == 200
        assert app.display_name.encode() in response.content

    def test_empty_state(self, authenticated_client: Client) -> None:
        response = authenticated_client.get(reverse("reviews:batch-list"))
        assert response.status_code == 200
        assert b"No imports yet" in response.content


class TestBatchDetail:
    def test_shows_batch_and_reviews(
        self, authenticated_client: Client, workspace: Workspace, app: App, user: User
    ) -> None:
        batch = ImportBatch.objects.create(
            workspace=workspace,
            app=app,
            source=ImportSource.PASTE,
            status=ImportStatus.COMPLETED,
            created_by=user,
        )
        Review.objects.create(
            workspace=workspace,
            app=app,
            import_batch=batch,
            text="Test review",
            text_normalized="test review",
            dedup_hash="abc123",
            prefilter_result=PrefilterResult.PASSED,
        )

        response = authenticated_client.get(reverse("reviews:batch-detail", args=[batch.id]))
        assert response.status_code == 200
        assert b"Test review" in response.content


class TestBatchStatusPartial:
    def test_returns_status_html(
        self, authenticated_client: Client, workspace: Workspace, app: App, user: User
    ) -> None:
        batch = ImportBatch.objects.create(
            workspace=workspace,
            app=app,
            source=ImportSource.PASTE,
            status=ImportStatus.COMPLETED,
            accepted_count=5,
            received_count=10,
            created_by=user,
        )

        response = authenticated_client.get(reverse("reviews:batch-status", args=[batch.id]))
        assert response.status_code == 200
        assert b"Import completed" in response.content
        assert b'data-status="completed"' in response.content
