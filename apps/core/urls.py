"""URL routes for the core app."""

from django.urls import path

from apps.core import views

app_name = "core"  # namespace: refer to routes as "core:home", "core:health-live", ...

urlpatterns = [
    path("", views.home, name="home"),
    path("ping/", views.send_ping, name="send-ping"),
    path("health/live/", views.health_live, name="health-live"),
    path("health/ready/", views.health_ready, name="health-ready"),
]
