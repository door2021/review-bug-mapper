"""Views for review import and batch management."""

import logging
import uuid
from pathlib import Path
from typing import cast

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.models import User
from apps.reviews.forms import FileImportForm, PasteImportForm
from apps.reviews.models import ImportSource, ImportStatus
from apps.reviews.selectors import get_batch_by_id, get_import_batches, get_reviews_for_batch
from apps.reviews.services import add_review_to_batch, complete_import_batch, create_import_batch
from apps.reviews.tasks import process_file_import
from apps.workspaces.decorators import workspace_required
from apps.workspaces.models import Workspace

logger = logging.getLogger(__name__)

UPLOAD_DIR = Path(settings.BASE_DIR) / "uploads"


@workspace_required
def import_paste(request: HttpRequest) -> HttpResponse:
    """Import reviews by pasting text."""
    workspace = cast(Workspace, request.workspace)  # type: ignore[attr-defined]
    user = cast(User, request.user)

    if request.method == "POST":
        form = PasteImportForm(workspace, request.POST)
        if form.is_valid():
            app = form.cleaned_data["app"]
            reviews_text = form.cleaned_data["reviews_text"]

            lines = [line.strip() for line in reviews_text.splitlines() if line.strip()]

            batch = create_import_batch(
                workspace=workspace,
                app=app,
                source=ImportSource.PASTE,
                created_by=user,
            )

            for line in lines:
                add_review_to_batch(batch=batch, text=line)

            complete_import_batch(batch=batch)
            return redirect("reviews:batch-detail", batch_id=batch.id)
    else:
        form = PasteImportForm(workspace)

    return render(request, "reviews/import_paste.html", {"form": form})


@workspace_required
def import_file(request: HttpRequest) -> HttpResponse:
    """Import reviews from uploaded file."""
    workspace = cast(Workspace, request.workspace)  # type: ignore[attr-defined]
    user = cast(User, request.user)

    if request.method == "POST":
        form = FileImportForm(workspace, request.POST, request.FILES)
        if form.is_valid():
            app = form.cleaned_data["app"]
            uploaded_file = form.cleaned_data["file"]

            UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            file_name = f"{uuid.uuid4()}_{uploaded_file.name}"
            file_path = UPLOAD_DIR / file_name

            with open(file_path, "wb") as f:
                for chunk in uploaded_file.chunks():
                    f.write(chunk)

            batch = create_import_batch(
                workspace=workspace,
                app=app,
                source=ImportSource.FILE,
                file_name=uploaded_file.name,
                created_by=user,
            )

            process_file_import.delay(batch.id, str(file_path))
            return redirect("reviews:batch-detail", batch_id=batch.id)
    else:
        form = FileImportForm(workspace)

    return render(request, "reviews/import_file.html", {"form": form})


@workspace_required
def batch_list(request: HttpRequest) -> HttpResponse:
    """List all import batches for workspace."""
    workspace = cast(Workspace, request.workspace)  # type: ignore[attr-defined]
    batches = get_import_batches(workspace=workspace)
    return render(request, "reviews/batch_list.html", {"batches": batches})


@workspace_required
def batch_detail(request: HttpRequest, batch_id: int) -> HttpResponse:
    """Show batch status and reviews."""
    workspace = cast(Workspace, request.workspace)  # type: ignore[attr-defined]
    batch = get_batch_by_id(workspace=workspace, batch_id=batch_id)
    if batch is None:
        raise get_object_or_404(workspace.reviews_importbatchs, id=batch_id)  # type: ignore[misc]
    reviews = get_reviews_for_batch(batch=batch)
    return render(
        request,
        "reviews/batch_detail.html",
        {"batch": batch, "reviews": reviews},
    )


@workspace_required
def batch_status_partial(request: HttpRequest, batch_id: int) -> HttpResponse:
    """HTMX endpoint for batch status polling."""
    workspace = cast(Workspace, request.workspace)  # type: ignore[attr-defined]
    batch = get_batch_by_id(workspace=workspace, batch_id=batch_id)
    if batch is None:
        return HttpResponse("Batch not found", status=404)
    is_polling = batch.status in (ImportStatus.PENDING, ImportStatus.PROCESSING)
    return render(
        request,
        "reviews/partials/batch_status.html",
        {"batch": batch, "is_polling": is_polling},
    )
