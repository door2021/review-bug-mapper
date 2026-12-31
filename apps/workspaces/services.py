"""Write operations for workspace management."""

from django.db import IntegrityError

from apps.accounts.models import User
from apps.workspaces.models import Membership, Role, Workspace


class MembershipExistsError(Exception):
    """Raised when trying to add a user who is already a member."""


def create_workspace(*, name: str, slug: str, owner: User) -> Workspace:
    """Create workspace and add owner as ADMIN member."""
    workspace = Workspace.objects.create(name=name, slug=slug)
    Membership.objects.create(
        workspace=workspace,
        user=owner,
        role=Role.ADMIN,
        invited_by=None,
    )
    return workspace


def add_member(*, workspace: Workspace, user: User, role: Role, invited_by: User) -> Membership:
    """Add user to workspace with role."""
    try:
        return Membership.objects.create(
            workspace=workspace,
            user=user,
            role=role,
            invited_by=invited_by,
        )
    except IntegrityError as e:
        raise MembershipExistsError(
            f"User {user.email} is already a member of {workspace.name}"
        ) from e


def update_member_role(*, membership: Membership, new_role: Role) -> Membership:
    """Change member's role."""
    membership.role = new_role
    membership.save(update_fields=["role"])
    return membership


def remove_member(*, membership: Membership) -> None:
    """Remove member from workspace."""
    membership.delete()
