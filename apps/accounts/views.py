from __future__ import annotations

from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LogoutView
from django.db import transaction
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse

from apps.accounts.forms import LoginForm, SignupForm
from apps.gamification.models import UserStats
from apps.gamification.services import LevelPolicy


class AppLogoutView(LogoutView):
    pass


def login_view(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("learning:home")

    form = LoginForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data["username"],
            password=form.cleaned_data["password"],
        )
        if user is None:
            messages.error(request, "❌ Логин немесе құпиясөз қате.")
        else:
            login(request, user)
            messages.success(request, "✅ Сәтті кірдіңіз!")
            return redirect(request.GET.get("next") or "learning:home")

    return render(request, "accounts/login.html", {"form": form})


@transaction.atomic
def signup_view(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("learning:home")

    form = SignupForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        user = form.save()

        # stats жоқ болып қалса — бірден жасаймыз
        UserStats.objects.get_or_create(user=user)

        # автоматты түрде кіргіземіз
        login(request, user)
        messages.success(request, "🎉 Тіркелу сәтті өтті! Енді оқу бастай беріңіз.")
        return redirect("learning:home")

    return render(request, "accounts/signup.html", {"form": form})


@login_required
def profile(request: HttpRequest) -> HttpResponse:
    stats = getattr(request.user, "stats", None)
    if stats is None:
        stats = UserStats.objects.create(user=request.user)

    badges = request.user.badges.select_related("badge").order_by("-awarded_at")[:24]

    policy = LevelPolicy()
    base = policy.base
    growth = policy.growth

    lvl = 1
    need = base
    remaining = stats.xp
    while remaining >= need:
        remaining -= need
        lvl += 1
        need += growth

    next_level_xp = need
    progress_to_next_percent = int((remaining / need) * 100) if need else 0

    return render(request, "accounts/profile.html", {
        "stats": stats,
        "badges": badges,
        "next_level_xp": next_level_xp,
        "progress_to_next_percent": progress_to_next_percent,
    })


