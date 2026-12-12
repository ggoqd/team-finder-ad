"""Админка пользователей."""

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import AdminPasswordChangeForm

from .forms import TeamFinderUserChangeForm, TeamFinderUserCreationForm


class TeamFinderUserAdmin(BaseUserAdmin):
    """Админка пользователя с входом по email."""

    add_form = TeamFinderUserCreationForm
    form = TeamFinderUserChangeForm
    change_password_form = AdminPasswordChangeForm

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
    ordering = ("-date_joined", "-id")
    filter_horizontal = ("groups", "user_permissions", "favorites")

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            "Личная информация",
            {"fields": ("name", "surname", "avatar", "about", "phone", "github_url")},
        ),
        ("Избранное", {"fields": ("favorites",)}),
        (
            "Права",
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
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


user_model = get_user_model()
admin.site.register(user_model, TeamFinderUserAdmin)
