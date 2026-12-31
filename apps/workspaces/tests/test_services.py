"""Tests for workspace services."""

import pytest

from apps.accounts.models import User
from apps.workspaces.models import Membership, Role, Workspace
from apps.workspaces.services import (
    MembershipExistsError,
    add_member,
    create_workspace,
    remove_member,
    update_member_role,
)


@pytest.fixture
def owner() -> User:
    """Create a workspace owner."""
    return User.objects.create_user(email="owner@example.com", password="testpass")


@pytest.fixture
def member() -> User:
    """Create a potential member."""
    return User.objects.create_user(email="member@example.com", password="testpass")


@pytest.mark.django_db
class TestCreateWorkspace:
    """Tests for create_workspace service."""

    def test_creates_workspace(self, owner: User) -> None:
        """Workspace is created with given name and slug."""
        workspace = create_workspace(name="Acme Corp", slug="acme", owner=owner)

        assert workspace.name == "Acme Corp"
        assert workspace.slug == "acme"
        assert Workspace.objects.filter(id=workspace.id).exists()

    def test_adds_owner_as_admin(self, owner: User) -> None:
        """Owner is added as ADMIN member."""
        workspace = create_workspace(name="Acme Corp", slug="acme", owner=owner)

        membership = Membership.objects.get(workspace=workspace, user=owner)
        assert membership.role == Role.ADMIN
        assert membership.invited_by is None


@pytest.mark.django_db
class TestAddMember:
    """Tests for add_member service."""

    def test_creates_membership(self, owner: User, member: User) -> None:
        """Member is added with correct role and inviter."""
        workspace = create_workspace(name="Acme", slug="acme", owner=owner)

        membership = add_member(workspace=workspace, user=member, role=Role.QA, invited_by=owner)

        assert membership.workspace == workspace
        assert membership.user == member
        assert membership.role == Role.QA
        assert membership.invited_by == owner

    def test_duplicate_raises_membership_exists_error(self, owner: User, member: User) -> None:
        """Adding same user twice raises MembershipExistsError."""
        workspace = create_workspace(name="Acme", slug="acme", owner=owner)
        add_member(workspace=workspace, user=member, role=Role.QA, invited_by=owner)

        with pytest.raises(MembershipExistsError):
            add_member(workspace=workspace, user=member, role=Role.VIEWER, invited_by=owner)


@pytest.mark.django_db
class TestUpdateMemberRole:
    """Tests for update_member_role service."""

    def test_updates_role(self, owner: User, member: User) -> None:
        """Member role is changed."""
        workspace = create_workspace(name="Acme", slug="acme", owner=owner)
        membership = add_member(
            workspace=workspace, user=member, role=Role.VIEWER, invited_by=owner
        )

        updated = update_member_role(membership=membership, new_role=Role.PM)

        assert updated.role == Role.PM
        membership.refresh_from_db()
        assert membership.role == Role.PM


@pytest.mark.django_db
class TestRemoveMember:
    """Tests for remove_member service."""

    def test_removes_membership(self, owner: User, member: User) -> None:
        """Membership is deleted from database."""
        workspace = create_workspace(name="Acme", slug="acme", owner=owner)
        membership = add_member(workspace=workspace, user=member, role=Role.QA, invited_by=owner)
        membership_id = membership.id

        remove_member(membership=membership)

        assert not Membership.objects.filter(id=membership_id).exists()
