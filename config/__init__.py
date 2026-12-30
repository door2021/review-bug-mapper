"""Project configuration package.

Importing the Celery app here means it loads whenever Django starts, so tasks can be
queued with `.delay()` from views. This is the pattern Celery's Django guide uses.
"""

from config.celery import app as celery_app

__all__ = ("celery_app",)
