"""Top-level URL routes. Each app owns its own urls.py; this file only includes them."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("workspaces/", include("apps.workspaces.urls")),
    path("reviews/", include("apps.reviews.urls")),
    path("", include("apps.core.urls")),
]
