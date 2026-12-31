"""URL routes for workspace management."""

from django.urls import path

from apps.workspaces import views

app_name = "workspaces"

urlpatterns = [
    path("select/", views.workspace_select, name="select"),
    path("create/", views.workspace_create, name="create"),
    path("switch/<slug:slug>/", views.workspace_switch, name="switch"),
]
