from django.urls import path

from .views import AppLogoutView, login_view, profile, signup_view

app_name = "accounts"

urlpatterns = [
    path("login/", login_view, name="login"),
    path("signup/", signup_view, name="signup"),
    path("logout/", AppLogoutView.as_view(), name="logout"),
    path("me/", profile, name="profile"),
]
