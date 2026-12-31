"""Tests for catalog selectors."""

import pytest

from apps.catalog.models import App
from apps.catalog.selectors import (
    get_app_by_id,
    get_app_by_package_name,
    get_apps_for_workspace,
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


@pytest.mark.django_db
class TestGetAppsForWorkspace:
    """Tests for get_apps_for_workspace selector."""

    def test_returns_workspace_apps(self, workspace: Workspace, app: App) -> None:
        """Returns apps belonging to workspace."""
        apps = get_apps_for_workspace(workspace=workspace)

        assert app in apps

    def test_excludes_other_workspace_apps(self, workspace: Workspace, app: App) -> None:
        """Apps from other workspaces are excluded."""
        other_ws = Workspace.objects.create(name="Other", slug="other")
        other_app = App.objects.create(
            workspace=other_ws,
            package_name="com.other.app",
            display_name="Other App",
        )

        apps = get_apps_for_workspace(workspace=workspace)

        assert app in apps
        assert other_app not in apps

    def test_returns_empty_for_no_apps(self) -> None:
        """Returns empty queryset for workspace with no apps."""
        empty_ws = Workspace.objects.create(name="Empty", slug="empty")

        apps = get_apps_for_workspace(workspace=empty_ws)

        assert apps.count() == 0


@pytest.mark.django_db
class TestGetAppById:
    """Tests for get_app_by_id selector."""

    def test_returns_app_when_exists(self, workspace: Workspace, app: App) -> None:
        """Returns app when ID matches in workspace."""
        result = get_app_by_id(workspace=workspace, app_id=app.id)

        assert result == app

    def test_returns_none_for_wrong_workspace(self, workspace: Workspace, app: App) -> None:
        """Returns None when app exists but in different workspace."""
        other_ws = Workspace.objects.create(name="Other", slug="other")

        result = get_app_by_id(workspace=other_ws, app_id=app.id)

        assert result is None

    def test_returns_none_for_nonexistent_id(self, workspace: Workspace) -> None:
        """Returns None for non-existent app ID."""
        result = get_app_by_id(workspace=workspace, app_id=99999)

        assert result is None


@pytest.mark.django_db
class TestGetAppByPackageName:
    """Tests for get_app_by_package_name selector."""

    def test_returns_app_when_exists(self, workspace: Workspace, app: App) -> None:
        """Returns app when package name matches in workspace."""
        result = get_app_by_package_name(workspace=workspace, package_name="com.example.app")

        assert result == app

    def test_returns_none_for_wrong_workspace(self, workspace: Workspace, app: App) -> None:
        """Returns None when app exists but in different workspace."""
        other_ws = Workspace.objects.create(name="Other", slug="other")

        result = get_app_by_package_name(workspace=other_ws, package_name="com.example.app")

        assert result is None

    def test_returns_none_for_nonexistent_package(self, workspace: Workspace) -> None:
        """Returns None for non-existent package name."""
        result = get_app_by_package_name(workspace=workspace, package_name="com.nonexistent")

        assert result is None
