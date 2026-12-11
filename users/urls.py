from django.urls import path

from . import views

app_name = "users"

urlpatterns = [
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("list/", views.UserListView.as_view(), name="list"),
    # В шаблонах header.html ссылка называется /users/edit-profile/ (без id).
    path("edit-profile/", views.profile_edit_view, name="edit-profile"),
    path("change-password/", views.change_password_view, name="change-password"),
    path("<int:pk>/edit/", views.profile_edit_view, name="edit"),
    path("<int:pk>/", views.UserDetailView.as_view(), name="detail"),
]
