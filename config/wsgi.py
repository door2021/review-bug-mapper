"""WSGI entry point, used by production servers such as Gunicorn.

Gunicorn imports `application` from here; `manage.py runserver` does not use this file.
"""

import os

from django.core.wsgi import get_wsgi_application

from config.env import load_env
from config.telemetry import configure_telemetry

load_env()
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")
configure_telemetry(role="web")  # before the app loads, so its middleware is traced

application = get_wsgi_application()
