"""Tests for the liveness and readiness endpoints."""

from unittest.mock import patch

import pytest
import redis
from django.urls import reverse


def test_live_returns_ok_without_touching_dependencies(client):
    response = client.get(reverse("core:health-live"))

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.django_db
def test_ready_returns_ok_when_dependencies_answer(client):
    with patch("apps.core.health.redis.Redis.ping", return_value=True):
        response = client.get(reverse("core:health-ready"))

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "checks": {"database": "ok", "redis": "ok"}}


@pytest.mark.django_db
def test_ready_returns_503_when_redis_is_down(client):
    with patch("apps.core.health.redis.Redis.ping", side_effect=redis.ConnectionError):
        response = client.get(reverse("core:health-ready"))

    assert response.status_code == 503
    assert response.json()["checks"] == {"database": "ok", "redis": "unavailable"}


def test_health_endpoints_reject_post(client):
    response = client.post(reverse("core:health-live"))

    assert response.status_code == 405
