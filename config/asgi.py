"""ASGI entry point, for async servers such as Uvicorn. Not used yet; kept for later."""

import os

from django.core.asgi import get_asgi_application

from config.env import load_env
from config.telemetry import configure_telemetry

load_env()
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")
configure_telemetry(role="web")

application = get_asgi_application()
