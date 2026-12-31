"""Tests for workspace decorators."""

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


class TestWorkspaceRequired:
    def test_redirects_unauthenticated_to_login(self, client: Client) -> None:
        response = client.get(reverse("reviews:batch-list"))
        assert response.status_code == 302
        assert "login" in response.url  # type: ignore[attr-defined]

    def test_redirects_no_workspace_to_select(self, client: Client, user: User) -> None:
        client.force_login(user)
        response = client.get(reverse("reviews:batch-list"))
        assert response.status_code == 302
        assert response.url == reverse("workspaces:select")  # type: ignore[attr-defined]

    def test_allows_access_with_workspace(
        self, client: Client, user: User, workspace: Workspace
    ) -> None:
        client.force_login(user)
        session = client.session
        session["workspace_slug"] = workspace.slug
        session.save()

        response = client.get(reverse("reviews:batch-list"))
        assert response.status_code == 200
