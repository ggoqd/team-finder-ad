"""Формы приложения users."""

from __future__ import annotations

from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.core.exceptions import ValidationError

from team_finder.constants import (
    GITHUB_URL_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    PHONE_FORM_MAX_LENGTH,
)

from .models import User
from .validators import normalize_phone, validate_github_url


class RegistrationForm(forms.ModelForm):
    """Регистрация: одно поле пароля, как в шаблоне."""

    password = forms.CharField(
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text=f"Минимум {PASSWORD_MIN_LENGTH} символов.",
    )

    class Meta:
        model = User
        fields = ("name", "surname", "email")

    def clean_email(self) -> str:
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Пользователь с таким email уже зарегистрирован.")
        return email

    def clean_password(self) -> str:
        password = self.cleaned_data["password"]
        password_validation.validate_password(password)
        return password

    def save(self, commit: bool = True) -> User:
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    """Вход по email."""

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={"autocomplete": "username"}),
    )
    password = forms.CharField(
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def clean_email(self) -> str:
        return self.cleaned_data["email"].strip().lower()


class ProfileEditForm(forms.ModelForm):
    """Редактирование профиля."""

    phone = forms.CharField(max_length=PHONE_FORM_MAX_LENGTH)
    github_url = forms.URLField(required=False, max_length=GITHUB_URL_MAX_LENGTH)

    class Meta:
        model = User
        fields = ("name", "surname", "avatar", "about", "phone", "github_url")
        widgets = {
            "about": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["avatar"].required = False
        self.fields["phone"].initial = self.instance.phone if self.instance.pk else ""

    def clean_phone(self) -> str:
        phone = normalize_phone(self.cleaned_data["phone"])
        queryset = User.objects.filter(phone=phone)
        if self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise ValidationError("Этот номер телефона уже указан у другого пользователя.")
        return phone

    def clean_github_url(self) -> str:
        return validate_github_url(self.cleaned_data.get("github_url", ""))


class ChangePasswordForm(forms.Form):
    """Смена пароля."""

    old_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )
    new_password1 = forms.CharField(
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    new_password2 = forms.CharField(
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def __init__(self, user: User, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_old_password(self) -> str:
        old_password = self.cleaned_data["old_password"]
        if not self.user.check_password(old_password):
            raise ValidationError("Текущий пароль указан неверно.")
        return old_password

    def clean_new_password2(self) -> str:
        password1 = self.cleaned_data.get("new_password1")
        password2 = self.cleaned_data.get("new_password2")
        if password1 and password2 and password1 != password2:
            raise ValidationError("Новые пароли не совпадают.")
        if password2:
            password_validation.validate_password(password2, self.user)
        return password2

    def save(self) -> User:
        self.user.set_password(self.cleaned_data["new_password1"])
        self.user.save(update_fields=["password"])
        return self.user


class TeamFinderUserCreationForm(UserCreationForm):
    """Форма создания пользователя в админке."""

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("email", "name", "surname", "phone")


class TeamFinderUserChangeForm(UserChangeForm):
    """Форма редактирования пользователя в админке."""

    class Meta(UserChangeForm.Meta):
        model = User
        fields = "__all__"
