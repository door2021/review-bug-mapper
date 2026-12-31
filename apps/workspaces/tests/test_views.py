"""Tests for workspace views."""

import pytest
from django.test import Client
from django.urls import reverse

from apps.accounts.models import User
from apps.workspaces.models import Membership, Role, Workspace

pytestmark = pytest.mark.django_db


@pytest.fixture
def user() -> User:
    return User.objects.create_user(email="test@example.com", password="testpass123")


@pytest.fixture
def workspace(user: User) -> Workspace:
    ws = Workspace.objects.create(name="Test Workspace", slug="test-workspace")
    Membership.objects.create(workspace=ws, user=user, role=Role.ADMIN)
    return ws


class TestWorkspaceSelect:
    def test_requires_login(self, client: Client) -> None:
        response = client.get(reverse("workspaces:select"))
        assert response.status_code == 302
        assert "login" in response.url  # type: ignore[attr-defined]

    def test_redirects_to_create_if_no_workspaces(self, client: Client, user: User) -> None:
        client.force_login(user)
        response = client.get(reverse("workspaces:select"))
        assert response.status_code == 302
        assert response.url == reverse("workspaces:create")  # type: ignore[attr-defined]

    def test_auto_selects_single_workspace(
        self, client: Client, user: User, workspace: Workspace
    ) -> None:
        client.force_login(user)
        response = client.get(reverse("workspaces:select"))
        assert response.status_code == 302
        assert response.url == reverse("reviews:batch-list")  # type: ignore[attr-defined]

        session = client.session
        assert session.get("workspace_slug") == workspace.slug

    def test_shows_list_for_multiple_workspaces(self, client: Client, user: User) -> None:
        ws1 = Workspace.objects.create(name="Workspace 1", slug="ws1")
        ws2 = Workspace.objects.create(name="Workspace 2", slug="ws2")
        Membership.objects.create(workspace=ws1, user=user, role=Role.ADMIN)
        Membership.objects.create(workspace=ws2, user=user, role=Role.ADMIN)

        client.force_login(user)
        response = client.get(reverse("workspaces:select"))
        assert response.status_code == 200
        assert b"Workspace 1" in response.content
        assert b"Workspace 2" in response.content


class TestWorkspaceSwitch:
    def test_switch_sets_session(self, client: Client, user: User, workspace: Workspace) -> None:
        client.force_login(user)
        response = client.get(reverse("workspaces:switch", args=[workspace.slug]))
        assert response.status_code == 302
        assert response.url == reverse("reviews:batch-list")  # type: ignore[attr-defined]

        session = client.session
        assert session.get("workspace_slug") == workspace.slug

    def test_switch_requires_membership(self, client: Client, user: User) -> None:
        other_ws = Workspace.objects.create(name="Other", slug="other")
        client.force_login(user)
        response = client.get(reverse("workspaces:switch", args=[other_ws.slug]))
        assert response.status_code == 404


class TestWorkspaceCreate:
    def test_create_page_renders(self, client: Client, user: User) -> None:
        client.force_login(user)
        response = client.get(reverse("workspaces:create"))
        assert response.status_code == 200
        assert b"Create a workspace" in response.content

    def test_create_workspace_and_set_session(self, client: Client, user: User) -> None:
        client.force_login(user)
        response = client.post(
            reverse("workspaces:create"),
            {"name": "New Workspace", "slug": "new-workspace"},
        )
        assert response.status_code == 302
        assert response.url == reverse("reviews:batch-list")  # type: ignore[attr-defined]

        workspace = Workspace.objects.get(slug="new-workspace")
        assert workspace.name == "New Workspace"
        assert Membership.objects.filter(workspace=workspace, user=user).exists()

        session = client.session
        assert session.get("workspace_slug") == "new-workspace"

    def test_create_duplicate_slug_error(
        self, client: Client, user: User, workspace: Workspace
    ) -> None:
        client.force_login(user)
        response = client.post(
            reverse("workspaces:create"),
            {"name": "Another", "slug": workspace.slug},
        )
        assert response.status_code == 200
        assert b"This slug is already taken" in response.content
