"""Load environment variables from the project's `.env` file.

Every entry point (manage.py, wsgi.py, asgi.py, celery.py) calls `load_env()` before
anything else, so Django settings and OpenTelemetry read the same values.

Variables already present in the real environment win over the file. That is how a
deployment overrides local defaults without editing `.env`.
"""

from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"


def load_env() -> None:
    """Copy values from `.env` into `os.environ`, without overwriting existing ones."""
    if ENV_FILE.exists():
        environ.Env.read_env(ENV_FILE, overwrite=False)
