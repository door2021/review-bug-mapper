"""Authentication forms for login and signup."""

from typing import Any

from django import forms
from django.contrib.auth import authenticate

from apps.accounts.models import User


class LoginForm(forms.Form):
    """Email and password login form."""

    email = forms.EmailField(
        widget=forms.EmailInput(
            attrs={
                "class": "block w-full rounded-lg border border-slate-300 px-3 py-2 "
                "focus:border-indigo-500 focus:ring-indigo-500",
                "placeholder": "you@example.com",
                "autofocus": True,
            }
        )
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "block w-full rounded-lg border border-slate-300 px-3 py-2 pr-10 "
                "focus:border-indigo-500 focus:ring-indigo-500",
            }
        )
    )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.user: User | None = None
        super().__init__(*args, **kwargs)

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean()
        if cleaned is None:
            return {}
        email = cleaned.get("email")
        password = cleaned.get("password")

        if email and password:
            self.user = authenticate(username=email, password=password)
            if self.user is None:
                raise forms.ValidationError("Invalid email or password.")
            if not self.user.is_active:
                raise forms.ValidationError("This account is inactive.")

        return cleaned


class SignupForm(forms.Form):
    """User registration form."""

    email = forms.EmailField(
        widget=forms.EmailInput(
            attrs={
                "class": "block w-full rounded-lg border border-slate-300 px-3 py-2 "
                "focus:border-indigo-500 focus:ring-indigo-500",
                "placeholder": "you@example.com",
                "autofocus": True,
            }
        )
    )
    full_name = forms.CharField(
        max_length=200,
        widget=forms.TextInput(
            attrs={
                "class": "block w-full rounded-lg border border-slate-300 px-3 py-2 "
                "focus:border-indigo-500 focus:ring-indigo-500",
                "placeholder": "Jane Doe",
            }
        ),
    )
    password = forms.CharField(
        min_length=8,
        widget=forms.PasswordInput(
            attrs={
                "class": "block w-full rounded-lg border border-slate-300 px-3 py-2 pr-10 "
                "focus:border-indigo-500 focus:ring-indigo-500",
            }
        ),
    )
    
    password_confirm = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "block w-full rounded-lg border border-slate-300 px-3 py-2 pr-10 "
                "focus:border-indigo-500 focus:ring-indigo-500",
            }
        ),
        label="Confirm password",
    )

    def clean_email(self) -> str:
        email: str = self.cleaned_data["email"]
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email.lower()

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean()
        if cleaned is None:
            return {}
        password = cleaned.get("password")
        password_confirm = cleaned.get("password_confirm")

        if password and password_confirm and password != password_confirm:
            raise forms.ValidationError("Passwords do not match.")

        return cleaned
