"""The Celery application: the background worker that runs pipeline tasks.

Start a worker with:  uv run celery -A config worker --loglevel=info
"""

import os
from typing import Any

from celery import Celery
from celery.signals import worker_process_init

from config.env import load_env
from config.telemetry import configure_telemetry

load_env()
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")

app = Celery("review_to_bug_mapper")

# Read every Django setting that starts with CELERY_ (CELERY_BROKER_URL -> broker_url).
app.config_from_object("django.conf:settings", namespace="CELERY")

# Find tasks.py in every installed app.
app.autodiscover_tasks()


@worker_process_init.connect
def _init_worker_telemetry(**_kwargs: Any) -> None:
    """Configure OpenTelemetry inside each worker child process.

    Celery's default pool forks child processes from the main worker. Background
    export threads do not survive a fork, so each child sets up its own.
    """
    configure_telemetry(role="worker")
