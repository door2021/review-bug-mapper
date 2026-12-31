"""Celery tasks for review processing."""

import csv
import logging
from pathlib import Path

from celery import shared_task

from apps.reviews.models import ImportBatch
from apps.reviews.services import add_review_to_batch, complete_import_batch, fail_import_batch

logger = logging.getLogger(__name__)

REQUIRED_COLUMN = "review_text"


def _read_csv(file_path: Path) -> list[dict[str, str]]:
    """Read CSV file and return list of row dicts."""
    with open(file_path, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        return list(reader)


def _read_xlsx(file_path: Path) -> list[dict[str, str]]:
    """Read XLSX file and return list of row dicts."""
    import openpyxl  # type: ignore[import-untyped]

    wb = openpyxl.load_workbook(file_path, read_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))

    if not rows:
        return []

    headers = [str(cell).strip() if cell else "" for cell in rows[0]]
    result = []
    for row in rows[1:]:
        row_dict = {}
        for i, cell in enumerate(row):
            if i < len(headers) and headers[i]:
                row_dict[headers[i]] = str(cell).strip() if cell else ""
        result.append(row_dict)
    return result


@shared_task
def process_file_import(batch_id: int, file_path: str) -> None:
    """Parse uploaded file and add reviews to batch."""
    try:
        batch = ImportBatch.objects.get(id=batch_id)
    except ImportBatch.DoesNotExist:
        logger.error("Batch %d not found", batch_id)
        return

    path = Path(file_path)
    try:
        if path.suffix.lower() == ".csv":
            rows = _read_csv(path)
        elif path.suffix.lower() == ".xlsx":
            rows = _read_xlsx(path)
        else:
            fail_import_batch(batch=batch, error_message=f"Unsupported file type: {path.suffix}")
            return

        if not rows:
            fail_import_batch(batch=batch, error_message="File is empty")
            return

        first_row_keys = [k.lower() for k in rows[0]]
        if REQUIRED_COLUMN not in first_row_keys:
            fail_import_batch(
                batch=batch, error_message=f"Missing required column: {REQUIRED_COLUMN}"
            )
            return

        column_name = None
        for key in rows[0]:
            if key.lower() == REQUIRED_COLUMN:
                column_name = key
                break

        for row in rows:
            text = row.get(column_name, "") if column_name else ""
            if text.strip():
                rating_str = row.get("rating", "") or row.get("Rating", "")
                rating = int(rating_str) if rating_str.isdigit() else None
                add_review_to_batch(
                    batch=batch,
                    text=text,
                    rating=rating,
                    store_review_id=row.get("store_review_id", ""),
                    app_version=row.get("app_version", ""),
                    device=row.get("device", ""),
                )

        complete_import_batch(batch=batch)

    except Exception as e:
        logger.exception("Failed to process file import for batch %d", batch_id)
        fail_import_batch(batch=batch, error_message=str(e))

    finally:
        if path.exists():
            path.unlink()
