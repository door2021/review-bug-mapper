"""Views for workspace selection and creation."""

from typing import cast

from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.models import User
from apps.workspaces.forms import WorkspaceCreateForm
from apps.workspaces.selectors import get_user_workspaces
from apps.workspaces.services import create_workspace


@login_required
def workspace_select(request: HttpRequest) -> HttpResponse:
    """List workspaces for user to select, auto-select if only one."""
    user = cast(User, request.user)
    workspaces = get_user_workspaces(user=user)

    if not workspaces.exists():
        return redirect("workspaces:create")

    if workspaces.count() == 1:
        workspace = workspaces.first()
        request.session["workspace_slug"] = workspace.slug  # type: ignore[union-attr]
        return redirect("reviews:batch-list")

    return render(request, "workspaces/select.html", {"workspaces": workspaces})


@login_required
def workspace_switch(request: HttpRequest, slug: str) -> HttpResponse:
    """Set session workspace to the given slug."""
    user = cast(User, request.user)
    workspaces = get_user_workspaces(user=user)
    workspace = get_object_or_404(workspaces, slug=slug)
    request.session["workspace_slug"] = workspace.slug
    return redirect("reviews:batch-list")


@login_required
def workspace_create(request: HttpRequest) -> HttpResponse:
    """Create a new workspace and set it as current."""
    user = cast(User, request.user)

    if request.method == "POST":
        form = WorkspaceCreateForm(request.POST)
        if form.is_valid():
            workspace = create_workspace(
                name=form.cleaned_data["name"],
                slug=form.cleaned_data["slug"],
                owner=user,
            )
            request.session["workspace_slug"] = workspace.slug
            return redirect("reviews:batch-list")
    else:
        form = WorkspaceCreateForm()

    return render(request, "workspaces/create.html", {"form": form})
