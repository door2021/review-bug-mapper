"""Dependency checks used by the readiness endpoint.

Each check returns a short status instead of raising, so one broken dependency
never hides the state of the others.
"""

import logging

import redis
from django.conf import settings
from django.db import connection
from django.db.utils import Error as DatabaseError

logger = logging.getLogger(__name__)

OK = "ok"
UNAVAILABLE = "unavailable"


def check_database() -> str:
    """Run a trivial query against PostgreSQL."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        logger.exception("Database health check failed")
        return UNAVAILABLE
    return OK


def check_redis() -> str:
    """Ping the Redis server that Celery uses as its broker."""
    try:
        client = redis.Redis.from_url(settings.REDIS_URL, socket_connect_timeout=2)
        client.ping()
    except redis.RedisError:
        logger.exception("Redis health check failed")
        return UNAVAILABLE
    return OK


def run_checks() -> dict[str, str]:
    """Run every dependency check and return {name: status}."""
    return {"database": check_database(), "redis": check_redis()}
