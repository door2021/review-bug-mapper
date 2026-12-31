"""Tests for Workspace and Membership models."""

import pytest
from django.db import IntegrityError

from apps.accounts.models import User
from apps.workspaces.models import Membership, Role, Workspace


@pytest.fixture
def user() -> User:
    """Create a test user."""
    return User.objects.create_user(email="test@example.com", password="testpass")


@pytest.fixture
def workspace() -> Workspace:
    """Create a test workspace."""
    return Workspace.objects.create(name="Test Workspace", slug="test-workspace")


@pytest.mark.django_db
class TestWorkspaceModel:
    """Tests for Workspace creation and constraints."""

    def test_workspace_create(self) -> None:
        """Workspace is created with name and slug."""
        workspace = Workspace.objects.create(
            name="My Workspace",
            slug="my-workspace",
        )

        assert workspace.name == "My Workspace"
        assert workspace.slug == "my-workspace"
        assert workspace.plan_tier == "free"

    def test_workspace_slug_unique(self) -> None:
        """Duplicate slug raises IntegrityError."""
        Workspace.objects.create(name="First", slug="same-slug")

        with pytest.raises(IntegrityError):
            Workspace.objects.create(name="Second", slug="same-slug")

    def test_workspace_str(self) -> None:
        """Workspace string representation is the name."""
        workspace = Workspace.objects.create(name="Display Name", slug="display")

        assert str(workspace) == "Display Name"


@pytest.mark.django_db
class TestMembershipModel:
    """Tests for Membership creation and constraints."""

    def test_membership_create(self, user: User, workspace: Workspace) -> None:
        """Membership links user to workspace with role."""
        membership = Membership.objects.create(
            workspace=workspace,
            user=user,
            role=Role.ADMIN,
        )

        assert membership.workspace == workspace
        assert membership.user == user
        assert membership.role == Role.ADMIN

    def test_membership_unique_per_workspace(self, user: User, workspace: Workspace) -> None:
        """Same user cannot join workspace twice."""
        Membership.objects.create(
            workspace=workspace,
            user=user,
            role=Role.ADMIN,
        )

        with pytest.raises(IntegrityError):
            Membership.objects.create(
                workspace=workspace,
                user=user,
                role=Role.VIEWER,
            )

    def test_membership_same_user_different_workspaces(self, user: User) -> None:
        """Same user can be member of different workspaces."""
        ws1 = Workspace.objects.create(name="Workspace 1", slug="ws1")
        ws2 = Workspace.objects.create(name="Workspace 2", slug="ws2")

        m1 = Membership.objects.create(workspace=ws1, user=user, role=Role.ADMIN)
        m2 = Membership.objects.create(workspace=ws2, user=user, role=Role.VIEWER)

        assert m1.workspace != m2.workspace

    def test_membership_roles(self) -> None:
        """All role values are valid TextChoices."""
        roles = [Role.ADMIN, Role.PM, Role.QA, Role.VIEWER]

        assert len(roles) == 4
        for role in roles:
            assert role in Role.values

    def test_membership_str(self, user: User, workspace: Workspace) -> None:
        """Membership string shows user, workspace, and role."""
        membership = Membership.objects.create(
            workspace=workspace,
            user=user,
            role=Role.QA,
        )

        assert str(membership) == f"{user} in {workspace} as qa"
