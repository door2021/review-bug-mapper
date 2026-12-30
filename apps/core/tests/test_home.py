"""Tests for the home page and the ping task."""

from unittest.mock import patch

from django.urls import reverse

from apps.core.tasks import ping


def test_home_page_renders(client):
    response = client.get(reverse("core:home"))

    assert response.status_code == 200
    assert b"Turn app reviews into bug reports" in response.content


def test_send_ping_queues_task_and_redirects(client):
    with patch("apps.core.views.ping.delay") as delay:
        response = client.post(reverse("core:send-ping"))

    delay.assert_called_once_with(source="home-page")
    assert response.status_code == 302
    assert response.url == reverse("core:home")


def test_send_ping_rejects_get(client):
    response = client.get(reverse("core:send-ping"))

    assert response.status_code == 405


def test_ping_task_answers_pong():
    assert ping.delay(source="test").get() == "pong"
