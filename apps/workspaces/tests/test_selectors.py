"""Tests for workspace selectors."""

import pytest

from apps.accounts.models import User
from apps.workspaces.models import Membership, Role, Workspace
from apps.workspaces.selectors import (
    get_membership,
    get_user_workspaces,
    get_workspace_by_slug,
    get_workspace_members,
)


@pytest.fixture
def user() -> User:
    """Create a test user."""
    return User.objects.create_user(email="user@example.com", password="testpass")


@pytest.fixture
def other_user() -> User:
    """Create another test user."""
    return User.objects.create_user(email="other@example.com", password="testpass")


@pytest.fixture
def workspace(user: User) -> Workspace:
    """Create a workspace with user as member."""
    ws = Workspace.objects.create(name="Test Workspace", slug="test")
    Membership.objects.create(workspace=ws, user=user, role=Role.ADMIN)
    return ws


@pytest.mark.django_db
class TestGetWorkspaceBySlug:
    """Tests for get_workspace_by_slug selector."""

    def test_returns_workspace_when_exists(self) -> None:
        """Returns workspace matching slug."""
        created = Workspace.objects.create(name="My Workspace", slug="my-workspace")

        result = get_workspace_by_slug(slug="my-workspace")

        assert result == created

    def test_returns_none_when_not_found(self) -> None:
        """Returns None for non-existent slug."""
        result = get_workspace_by_slug(slug="nonexistent")

        assert result is None


@pytest.mark.django_db
class TestGetUserWorkspaces:
    """Tests for get_user_workspaces selector."""

    def test_returns_user_workspaces(self, user: User, workspace: Workspace) -> None:
        """Returns workspaces where user is a member."""
        workspaces = get_user_workspaces(user=user)

        assert workspace in workspaces

    def test_excludes_other_workspaces(self, user: User, workspace: Workspace) -> None:
        """Excludes workspaces where user is not a member."""
        other_ws = Workspace.objects.create(name="Other", slug="other")

        workspaces = get_user_workspaces(user=user)

        assert other_ws not in workspaces
        assert workspace in workspaces

    def test_returns_empty_for_no_memberships(self, other_user: User) -> None:
        """Returns empty queryset for user with no memberships."""
        Workspace.objects.create(name="Some Workspace", slug="some")

        workspaces = get_user_workspaces(user=other_user)

        assert workspaces.count() == 0


@pytest.mark.django_db
class TestGetWorkspaceMembers:
    """Tests for get_workspace_members selector."""

    def test_returns_all_members(self, workspace: Workspace, other_user: User) -> None:
        """Returns all memberships for workspace."""
        Membership.objects.create(workspace=workspace, user=other_user, role=Role.QA)

        members = get_workspace_members(workspace=workspace)

        assert members.count() == 2

    def test_returns_empty_for_no_members(self) -> None:
        """Returns empty queryset for workspace with no members."""
        ws = Workspace.objects.create(name="Empty", slug="empty")

        members = get_workspace_members(workspace=ws)

        assert members.count() == 0


@pytest.mark.django_db
class TestGetMembership:
    """Tests for get_membership selector."""

    def test_returns_membership_when_exists(self, user: User, workspace: Workspace) -> None:
        """Returns membership for user in workspace."""
        membership = get_membership(workspace=workspace, user=user)

        assert membership is not None
        assert membership.user == user
        assert membership.workspace == workspace

    def test_returns_none_when_not_member(self, other_user: User, workspace: Workspace) -> None:
        """Returns None when user is not a member."""
        membership = get_membership(workspace=workspace, user=other_user)

        assert membership is None
