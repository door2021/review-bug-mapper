"""Middleware to attach workspace context to requests."""

from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

from apps.workspaces.selectors import get_membership, get_workspace_by_slug


class WorkspaceMiddleware:
    """Read workspace_slug from session and attach workspace + membership to request."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        request.workspace = None  # type: ignore[attr-defined]
        request.membership = None  # type: ignore[attr-defined]

        if request.user.is_authenticated:
            workspace_slug = request.session.get("workspace_slug")
            if workspace_slug:
                workspace = get_workspace_by_slug(slug=workspace_slug)
                if workspace:
                    membership = get_membership(workspace=workspace, user=request.user)
                    if membership:
                        request.workspace = workspace  # type: ignore[attr-defined]
                        request.membership = membership  # type: ignore[attr-defined]

        return self.get_response(request)
