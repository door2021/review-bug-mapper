"""Tests for workspace middleware."""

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


class TestWorkspaceMiddleware:
    def test_attaches_workspace_from_session(
        self, client: Client, user: User, workspace: Workspace
    ) -> None:
        client.force_login(user)
        session = client.session
        session["workspace_slug"] = workspace.slug
        session.save()

        response = client.get(reverse("core:home"))
        assert response.status_code == 200
        assert response.wsgi_request.workspace == workspace  # type: ignore[attr-defined]

    def test_no_workspace_when_not_member(self, client: Client, user: User) -> None:
        other_ws = Workspace.objects.create(name="Other", slug="other")

        client.force_login(user)
        session = client.session
        session["workspace_slug"] = other_ws.slug
        session.save()

        response = client.get(reverse("core:home"))
        assert response.wsgi_request.workspace is None  # type: ignore[attr-defined]

    def test_no_workspace_for_anonymous(self, client: Client) -> None:
        response = client.get(reverse("core:home"))
        assert response.wsgi_request.workspace is None  # type: ignore[attr-defined]
