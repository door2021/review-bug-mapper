"""Tests for the App model."""

import pytest
from django.db import IntegrityError

from apps.catalog.models import App, Store
from apps.workspaces.models import Workspace


@pytest.fixture
def workspace() -> Workspace:
    """Create a test workspace."""
    return Workspace.objects.create(name="Test Workspace", slug="test-workspace")


@pytest.mark.django_db
class TestAppModel:
    """Tests for App creation and constraints."""

    def test_app_create(self, workspace: Workspace) -> None:
        """App is created with package name and display name."""
        app = App.objects.create(
            workspace=workspace,
            package_name="com.example.app",
            display_name="Example App",
        )

        assert app.package_name == "com.example.app"
        assert app.display_name == "Example App"
        assert app.store == Store.GOOGLE_PLAY
        assert app.workspace == workspace

    def test_app_unique_per_workspace(self, workspace: Workspace) -> None:
        """Same package name cannot exist twice in same workspace."""
        App.objects.create(
            workspace=workspace,
            package_name="com.example.app",
            display_name="First",
        )

        with pytest.raises(IntegrityError):
            App.objects.create(
                workspace=workspace,
                package_name="com.example.app",
                display_name="Second",
            )

    def test_app_same_package_different_workspaces(self) -> None:
        """Same package name can exist in different workspaces."""
        ws1 = Workspace.objects.create(name="Workspace 1", slug="ws1")
        ws2 = Workspace.objects.create(name="Workspace 2", slug="ws2")

        app1 = App.objects.create(
            workspace=ws1,
            package_name="com.example.app",
            display_name="App in WS1",
        )
        app2 = App.objects.create(
            workspace=ws2,
            package_name="com.example.app",
            display_name="App in WS2",
        )

        assert app1.package_name == app2.package_name
        assert app1.workspace != app2.workspace

    def test_app_str(self, workspace: Workspace) -> None:
        """App string representation is the display name."""
        app = App.objects.create(
            workspace=workspace,
            package_name="com.example.app",
            display_name="My App Name",
        )

        assert str(app) == "My App Name"
