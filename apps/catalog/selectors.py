"""Read operations for app catalog queries."""

from django.db.models import QuerySet

from apps.catalog.models import App
from apps.workspaces.models import Workspace


def get_apps_for_workspace(*, workspace: Workspace) -> QuerySet[App]:
    """All apps tracked by workspace."""
    return App.objects.filter(workspace=workspace)


def get_app_by_id(*, workspace: Workspace, app_id: int) -> App | None:
    """Workspace-scoped lookup by primary key."""
    return App.objects.filter(workspace=workspace, id=app_id).first()


def get_app_by_package_name(*, workspace: Workspace, package_name: str) -> App | None:
    """Workspace-scoped lookup by package name."""
    return App.objects.filter(workspace=workspace, package_name=package_name).first()
