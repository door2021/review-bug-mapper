"""Authentication views for login, logout, and signup."""

from django.contrib.auth import login, logout
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from apps.accounts.forms import LoginForm, SignupForm
from apps.accounts.services import create_user


def login_view(request: HttpRequest) -> HttpResponse:
    """Display login form and authenticate user."""
    if request.user.is_authenticated:
        return redirect("workspaces:select")

    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid() and form.user is not None:
            login(request, form.user)
            next_url = request.GET.get("next", "workspaces:select")
            return redirect(next_url)
    else:
        form = LoginForm()

    return render(request, "accounts/login.html", {"form": form})


def logout_view(request: HttpRequest) -> HttpResponse:
    """Log out user and clear session."""
    logout(request)
    return redirect("core:home")


def signup_view(request: HttpRequest) -> HttpResponse:
    """Display signup form and create new user."""
    if request.user.is_authenticated:
        return redirect("workspaces:select")

    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            user = create_user(
                email=form.cleaned_data["email"],
                password=form.cleaned_data["password"],
                full_name=form.cleaned_data["full_name"],
            )
            login(request, user)
            return redirect("workspaces:create")
    else:
        form = SignupForm()

    return render(request, "accounts/signup.html", {"form": form})
