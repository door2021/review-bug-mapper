"""View decorators for workspace access control."""

from collections.abc import Callable
from functools import wraps

from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect


def workspace_required[F: Callable[..., HttpResponse]](view_func: F) -> F:
    """Require authenticated user with active workspace."""

    @wraps(view_func)
    def wrapper(request: HttpRequest, *args: object, **kwargs: object) -> HttpResponse:
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        if not getattr(request, "workspace", None):
            return redirect("workspaces:select")
        return view_func(request, *args, **kwargs)

    return wrapper  # type: ignore[return-value]
