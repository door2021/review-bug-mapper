"""App registration for the catalog app."""

from django.apps import AppConfig


class CatalogConfig(AppConfig):
    """Google Play and App Store apps being tracked."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.catalog"
    label = "catalog"
