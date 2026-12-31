"""Write operations for app catalog management."""

from django.db import IntegrityError

from apps.accounts.models import User
from apps.catalog.models import App, Store
from apps.workspaces.models import Workspace


class DuplicatePackageError(Exception):
    """Raised when package_name already exists in workspace."""


def create_app(
    *,
    workspace: Workspace,
    package_name: str,
    display_name: str,
    store: Store = Store.GOOGLE_PLAY,
    created_by: User | None = None,
) -> App:
    """Add app to workspace for tracking."""
    try:
        return App.objects.create(
            workspace=workspace,
            package_name=package_name,
            display_name=display_name,
            store=store,
            created_by=created_by,
        )
    except IntegrityError as e:
        raise DuplicatePackageError(
            f"App with package {package_name} already exists in workspace"
        ) from e


def update_app(*, app: App, display_name: str) -> App:
    """Update app display name."""
    app.display_name = display_name
    app.save(update_fields=["display_name"])
    return app


def delete_app(*, app: App) -> None:
    """Remove app and all its reviews."""
    app.delete()
