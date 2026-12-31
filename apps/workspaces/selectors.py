"""Read operations for workspace queries."""

from django.db.models import QuerySet

from apps.accounts.models import User
from apps.workspaces.models import Membership, Workspace


def get_workspace_by_slug(*, slug: str) -> Workspace | None:
    """Fetch workspace by its unique slug."""
    return Workspace.objects.filter(slug=slug).first()


def get_user_workspaces(*, user: User) -> QuerySet[Workspace]:
    """Workspaces where user is a member."""
    return Workspace.objects.filter(memberships__user=user)


def get_workspace_members(*, workspace: Workspace) -> QuerySet[Membership]:
    """All memberships for a workspace."""
    return Membership.objects.filter(workspace=workspace).select_related("user")


def get_membership(*, workspace: Workspace, user: User) -> Membership | None:
    """Fetch membership for a user in a workspace."""
    return Membership.objects.filter(workspace=workspace, user=user).first()
