"""Settings for the test suite (pytest).

Defaults are set before importing base.py, so tests run without a .env file
(for example in CI). Real environment variables still win.
"""

import os

os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-not-a-secret")
os.environ.setdefault("DATABASE_URL", "postgres://rbm:rbm@localhost:5432/rbm")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ["OTEL_ENABLED"] = "false"  # tests never export telemetry

from .base import *

DEBUG = False

# Hashing passwords properly is slow on purpose; tests do not need that.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Run Celery tasks inline, in the test process, instead of sending them to Redis.
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# Files saved during tests stay in memory and vanish afterwards.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
