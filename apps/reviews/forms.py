"""Forms for review import."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from django import forms

if TYPE_CHECKING:
    from django.core.files.uploadedfile import UploadedFile

from apps.catalog.models import App
from apps.workspaces.models import Workspace

ALLOWED_EXTENSIONS = ["csv", "xlsx"]


class PasteImportForm(forms.Form):
    """Import reviews by pasting text, one review per line."""

    app = forms.ModelChoiceField(
        queryset=App.objects.none(),
        widget=forms.Select(
            attrs={
                "class": "block w-full rounded-lg border border-slate-300 px-3 py-2 "
                "focus:border-indigo-500 focus:ring-indigo-500",
            }
        ),
    )
    reviews_text = forms.CharField(
        widget=forms.Textarea(
            attrs={
                "class": "block w-full rounded-lg border border-slate-300 px-3 py-2 "
                "focus:border-indigo-500 focus:ring-indigo-500 font-mono text-sm",
                "rows": 10,
                "placeholder": "Paste reviews here, one per line...",
            }
        ),
        help_text="Enter one review per line.",
    )

    def __init__(self, workspace: Workspace, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["app"].queryset = App.objects.filter(workspace=workspace)  # type: ignore[attr-defined]


class FileImportForm(forms.Form):
    """Import reviews from CSV or XLSX file."""

    app = forms.ModelChoiceField(
        queryset=App.objects.none(),
        widget=forms.Select(
            attrs={
                "class": "block w-full rounded-lg border border-slate-300 px-3 py-2 "
                "focus:border-indigo-500 focus:ring-indigo-500",
            }
        ),
    )
    file = forms.FileField(
        widget=forms.FileInput(
            attrs={
                "class": "block w-full text-sm text-slate-500 file:mr-4 file:rounded-lg "
                "file:border-0 file:bg-indigo-50 file:px-4 file:py-2 file:text-sm "
                "file:font-semibold file:text-indigo-700 hover:file:bg-indigo-100",
                "accept": ".csv,.xlsx",
            }
        ),
        help_text="CSV or XLSX with a 'review_text' column.",
    )

    def __init__(self, workspace: Workspace, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["app"].queryset = App.objects.filter(workspace=workspace)  # type: ignore[attr-defined]

    def clean_file(self) -> UploadedFile[bytes]:
        uploaded_file: UploadedFile[bytes] = self.cleaned_data["file"]
        name = (uploaded_file.name or "").lower()
        extension = name.rsplit(".", 1)[-1] if "." in name else ""
        if extension not in ALLOWED_EXTENSIONS:
            raise forms.ValidationError(
                f"Unsupported file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
            )
        return uploaded_file
