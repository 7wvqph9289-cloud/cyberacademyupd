from django.urls import path
from . import views

app_name = "learning"

urlpatterns = [
    # Home
    path("", views.home, name="home"),

    # Courses
    path("courses/", views.course_list, name="course_list"),
    path("courses/<slug:slug>/", views.course_page, name="course_detail"),
    path("courses/<slug:course_slug>/lessons/<slug:lesson_slug>/", views.lesson_detail, name="lesson_detail"),
    path("courses/<slug:course_slug>/lessons/<slug:lesson_slug>/quiz/", views.quiz_take, name="quiz_take"),

    # Leaderboard
    path("leaderboard/", views.leaderboard, name="leaderboard"),

    # ✅ Games Hub (бір бетте барлық ойындар)
    path("games/", views.games_hub, name="games_hub"),

    # Games (Phish Hunt) — ескі маршруттар сақталды
    path("game/phish/", views.phish_hunt, name="phish_hunt"),
    path("game/phish/answer/", views.phish_answer, name="phish_answer"),
    path("game/phish/reset/", views.phish_reset, name="phish_reset"),

    # Games (Password Forge)
    path("games/password-forge/", views.password_forge, name="password_forge"),
    path("games/url-inspector/", views.url_inspector, name="url_inspector"),
    path("games/url-inspector/answer/", views.url_answer, name="url_answer"),
    path("games/url-inspector/reset/", views.url_reset, name="url_reset"),
    path("games/url-inspector/", views.url_inspector, name="url_inspector"),
    path("games/url-inspector/answer/", views.url_answer, name="url_answer"),
    path("games/url-inspector/reset/", views.url_reset, name="url_reset"),
    path("games/incident-triage/", views.incident_triage, name="incident_triage"),
    path("games/incident-triage/answer/", views.triage_answer, name="triage_answer"),
    path("games/incident-triage/reset/", views.triage_reset, name="triage_reset"),
    path("games/download-trap/", views.download_trap, name="download_trap"),
    path("games/download-trap/answer/", views.download_answer, name="download_answer"),
    path("games/download-trap/reset/", views.download_reset, name="download_reset"),
    path("games/3d/", views.cyber_3d, name="cyber_3d"),
    path("courses/<slug:course_slug>/certificate/", views.certificate_view, name="certificate_view"),
    path("courses/<slug:course_slug>/certificate/download/", views.certificate_download, name="certificate_download"),







]
