"""App registration for the reviews app."""

from django.apps import AppConfig


class ReviewsConfig(AppConfig):
    """Review intake, storage, and deduplication."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.reviews"
    label = "reviews"
