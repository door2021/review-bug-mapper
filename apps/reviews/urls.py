"""URL routes for review import and batches."""

from django.urls import path

from apps.reviews import views

app_name = "reviews"

urlpatterns = [
    path("import/paste/", views.import_paste, name="import-paste"),
    path("import/file/", views.import_file, name="import-file"),
    path("batches/", views.batch_list, name="batch-list"),
    path("batches/<int:batch_id>/", views.batch_detail, name="batch-detail"),
    path("batches/<int:batch_id>/status/", views.batch_status_partial, name="batch-status"),
]
