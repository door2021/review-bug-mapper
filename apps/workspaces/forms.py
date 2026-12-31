"""Forms for workspace management."""

from django import forms
from django.utils.text import slugify

from apps.workspaces.models import Workspace


class WorkspaceCreateForm(forms.Form):
    """Form to create a new workspace."""

    name = forms.CharField(
        max_length=200,
        widget=forms.TextInput(
            attrs={
                "class": "block w-full rounded-lg border border-slate-300 px-3 py-2 "
                "focus:border-indigo-500 focus:ring-indigo-500",
                "placeholder": "My Company",
                "autofocus": True,
            }
        ),
    )
    slug = forms.SlugField(
        max_length=50,
        widget=forms.TextInput(
            attrs={
                "class": "block w-full rounded-lg border border-slate-300 px-3 py-2 "
                "focus:border-indigo-500 focus:ring-indigo-500",
                "placeholder": "my-company",
            }
        ),
        help_text="URL-friendly identifier. Letters, numbers, and hyphens only.",
    )

    suggested_slug: str = ""

    def clean_slug(self) -> str:
        slug: str = self.cleaned_data["slug"]
        if Workspace.objects.filter(slug=slug).exists():
            raise forms.ValidationError("This slug is already taken.")
        return slug

    def clean_name(self) -> str:
        name: str = self.cleaned_data["name"]
        suggested_slug = slugify(name)[:50]
        if not self.data.get("slug") and suggested_slug:
            self.suggested_slug = suggested_slug
        return name
