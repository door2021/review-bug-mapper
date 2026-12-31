"""Settings shared by every environment.

Anything secret or machine-specific is read from environment variables (see
.env.example), never written here. That follows the twelve-factor app rule:
the same code runs everywhere, only the environment changes.
"""

from pathlib import Path

import environ

from config.env import load_env

BASE_DIR = Path(__file__).resolve().parent.parent.parent

load_env()  # no-op if the entry point already did it
env = environ.Env()

# ------------------------------------------------------------------ Core
SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = env.bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS: list[str] = env.list("DJANGO_ALLOWED_HOSTS", default=[])

INSTALLED_APPS = [
    # Django's own apps
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party apps
    "django_tailwind_cli",
    # Our apps
    "apps.accounts",
    "apps.workspaces",
    "apps.catalog",
    "apps.reviews",
    "apps.core",
]

AUTH_USER_MODEL = "accounts.User"

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.workspaces.middleware.WorkspaceMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # Project-wide templates (base layout). App templates live in each app.
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.workspaces.context_processors.workspace",
            ],
        },
    },
]

# ------------------------------------------------------------------ Database
# DATABASE_URL looks like postgres://user:password@host:5432/name
DATABASES = {"default": env.db("DATABASE_URL")}
DATABASES["default"]["CONN_MAX_AGE"] = 60  # reuse connections for 60 s
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True  # test a reused connection first

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ------------------------------------------------------------------ Auth
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "workspaces:select"
LOGOUT_REDIRECT_URL = "core:home"

# ------------------------------------------------------------------ Time and language
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"  # store and compute in UTC; convert only for display
USE_I18N = True
USE_TZ = True

# ------------------------------------------------------------------ Static files and Tailwind
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "assets"]  # built CSS lands in assets/css/
STATIC_ROOT = BASE_DIR / "staticfiles"  # `collectstatic` target for deployment

# Our Tailwind entry file, and where the compiled CSS goes (inside assets/).
TAILWIND_CLI_SRC_CSS = "tailwind/source.css"
TAILWIND_CLI_DIST_CSS = "css/app.css"

# ------------------------------------------------------------------ Redis and Celery
REDIS_URL = env("REDIS_URL")

CELERY_BROKER_URL = REDIS_URL
# Pipeline stages save their output in PostgreSQL (ADR-008), so Celery's own
# result store is not needed.
CELERY_TASK_IGNORE_RESULT = True
# Acknowledge a task only after it finishes, so a crashed worker's task is retried.
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True
# Take one task at a time; pipeline tasks are long, and prefetching starves other workers.
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_TASK_TIME_LIMIT = 10 * 60  # hard kill after 10 minutes
CELERY_TASK_SOFT_TIME_LIMIT = 9 * 60  # raise SoftTimeLimitExceeded first, to clean up
CELERY_TIMEZONE = TIME_ZONE
# Keep our LOGGING config (with trace IDs) in the worker instead of Celery's own format.
CELERY_WORKER_HIJACK_ROOT_LOGGER = False

# ------------------------------------------------------------------ Logging
LOG_LEVEL = env("LOG_LEVEL", default="INFO")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "trace_context": {"()": "config.logging.TraceContextFilter"},
    },
    "formatters": {
        "console": {
            "format": (
                "%(asctime)s %(levelname)-7s %(name)s "
                "[trace=%(trace_id)s span=%(span_id)s] %(message)s"
            ),
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "console",
            "filters": ["trace_context"],
        },
    },
    "root": {"handlers": ["console"], "level": LOG_LEVEL},
    "loggers": {
        # Django logs every request at INFO; keep the server quieter.
        "django.server": {"level": "WARNING"},
    },
}
