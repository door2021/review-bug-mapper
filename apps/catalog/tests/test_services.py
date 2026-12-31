"""Tests for catalog services."""

import pytest

from apps.accounts.models import User
from apps.catalog.models import App, Store
from apps.catalog.services import (
    DuplicatePackageError,
    create_app,
    delete_app,
    update_app,
)
from apps.workspaces.models import Workspace


@pytest.fixture
def workspace() -> Workspace:
    """Create a test workspace."""
    return Workspace.objects.create(name="Test Workspace", slug="test")


@pytest.fixture
def user() -> User:
    """Create a test user."""
    return User.objects.create_user(email="user@example.com", password="testpass")


@pytest.mark.django_db
class TestCreateApp:
    """Tests for create_app service."""

    def test_creates_app(self, workspace: Workspace) -> None:
        """App is created with workspace FK."""
        app = create_app(
            workspace=workspace,
            package_name="com.example.app",
            display_name="Example App",
        )

        assert app.workspace == workspace
        assert app.package_name == "com.example.app"
        assert app.display_name == "Example App"
        assert app.store == Store.GOOGLE_PLAY

    def test_creates_app_with_user(self, workspace: Workspace, user: User) -> None:
        """App tracks created_by user."""
        app = create_app(
            workspace=workspace,
            package_name="com.example.app",
            display_name="Example App",
            created_by=user,
        )

        assert app.created_by == user

    def test_duplicate_package_raises_error(self, workspace: Workspace) -> None:
        """Same package_name in workspace raises DuplicatePackageError."""
        create_app(
            workspace=workspace,
            package_name="com.example.app",
            display_name="First App",
        )

        with pytest.raises(DuplicatePackageError):
            create_app(
                workspace=workspace,
                package_name="com.example.app",
                display_name="Second App",
            )

    def test_same_package_different_workspaces(self) -> None:
        """Same package_name allowed in different workspaces."""
        ws1 = Workspace.objects.create(name="WS1", slug="ws1")
        ws2 = Workspace.objects.create(name="WS2", slug="ws2")

        app1 = create_app(
            workspace=ws1,
            package_name="com.example.app",
            display_name="App in WS1",
        )
        app2 = create_app(
            workspace=ws2,
            package_name="com.example.app",
            display_name="App in WS2",
        )

        assert app1.package_name == app2.package_name
        assert app1.workspace != app2.workspace


@pytest.mark.django_db
class TestUpdateApp:
    """Tests for update_app service."""

    def test_updates_display_name(self, workspace: Workspace) -> None:
        """App display name is updated."""
        app = create_app(
            workspace=workspace,
            package_name="com.example.app",
            display_name="Old Name",
        )

        updated = update_app(app=app, display_name="New Name")

        assert updated.display_name == "New Name"
        app.refresh_from_db()
        assert app.display_name == "New Name"


@pytest.mark.django_db
class TestDeleteApp:
    """Tests for delete_app service."""

    def test_deletes_app(self, workspace: Workspace) -> None:
        """App is removed from database."""
        app = create_app(
            workspace=workspace,
            package_name="com.example.app",
            display_name="To Delete",
        )
        app_id = app.id

        delete_app(app=app)

        assert not App.objects.filter(id=app_id).exists()
