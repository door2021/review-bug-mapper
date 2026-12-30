#!/usr/bin/env python
"""Django's command-line entry point: runserver, migrate, makemigrations, shell, ..."""

import os
import sys


def main() -> None:
    from config.env import load_env
    from config.telemetry import configure_telemetry

    load_env()
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")

    # Only the development server handles requests worth tracing. Commands such as
    # `migrate` or `shell` run without telemetry.
    if len(sys.argv) > 1 and sys.argv[1] == "runserver":
        configure_telemetry(role="web")

    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
