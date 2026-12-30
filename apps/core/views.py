"""Views for the core app.

Views stay thin: read the request, call a function that does the work, return a
response. Business logic belongs in services (added with the first real feature).
"""

from django.contrib import messages
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_POST

from apps.core.health import OK, run_checks
from apps.core.tasks import ping


@require_GET
def home(request: HttpRequest) -> HttpResponse:
    """Landing page."""
    return render(request, "core/home.html")


@require_POST
def send_ping(request: HttpRequest) -> HttpResponse:
    """Queue a ping task, then return to the home page (Post/Redirect/Get)."""
    ping.delay(source="home-page")
    messages.success(request, "Ping task queued. Check the worker log and Grafana.")
    return redirect("core:home")


@require_GET
def health_live(request: HttpRequest) -> JsonResponse:
    """Liveness: the process is up and can answer. Checks no dependencies."""
    return JsonResponse({"status": OK})


@require_GET
def health_ready(request: HttpRequest) -> JsonResponse:
    """Readiness: the app can serve real traffic, so its dependencies must answer."""
    checks = run_checks()
    ready = all(status == OK for status in checks.values())
    return JsonResponse(
        {"status": OK if ready else "unavailable", "checks": checks},
        status=200 if ready else 503,
    )
