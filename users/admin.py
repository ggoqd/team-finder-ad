"""Админка пользователей.

Задание требует от администратора возможности:
* создавать, блокировать и удалять аккаунты;
* менять пароль любого пользователя;
* редактировать и удалять любые проекты (см. projects/admin.py).
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from .models import User


class TeamFinderUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("email", "name", "surname", "phone")


class TeamFinderUserChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = User
        fields = "__all__"


@admin.register(User)
class TeamFinderUserAdmin(BaseUserAdmin):
    add_form = TeamFinderUserCreationForm
    form = TeamFinderUserChangeForm
    change_password_form = AdminPasswordChangeForm
    model = User

    list_display = (
        "email",
        "name",
        "surname",
        "phone",
        "is_active",
        "is_staff",
        "date_joined",
    )
    list_filter = ("is_active", "is_staff", "is_superuser")
    search_fields = ("email", "name", "surname", "phone")
    # Новые пользователи сверху — как в чек-листе сдачи.
    ordering = ("-date_joined", "-id")
    filter_horizontal = ("groups", "user_permissions", "favorites")

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Личная информация", {"fields": ("name", "surname", "avatar", "about", "phone", "github_url")}),
        ("Избранное", {"fields": ("favorites",)}),
        ("Права", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Даты", {"fields": ("last_login", "date_joined")}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "name", "surname", "phone", "password1", "password2"),
            },
        ),
    )
