"""Модель пользователя."""

from __future__ import annotations

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone

from team_finder.constants import (
    ABOUT_MAX_LENGTH,
    GITHUB_URL_MAX_LENGTH,
    NAME_MAX_LENGTH,
    PHONE_MAX_LENGTH,
    SURNAME_MAX_LENGTH,
)

from .managers import UserManager
from .services import generate_default_avatar
from .validators import normalize_phone, validate_github_url


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("Email", unique=True)
    name = models.CharField("Имя", max_length=NAME_MAX_LENGTH)
    surname = models.CharField("Фамилия", max_length=SURNAME_MAX_LENGTH)
    avatar = models.ImageField(
        "Аватар",
        upload_to="avatars/",
        blank=True,
        help_text="Если не загрузить файл, будет сгенерирована заглушка.",
    )
    phone = models.CharField(
        "Телефон",
        max_length=PHONE_MAX_LENGTH,
        unique=True,
        blank=True,
        null=True,
        help_text="Формат: 8XXXXXXXXXX или +7XXXXXXXXXX",
    )
    github_url = models.URLField("Ссылка на GitHub", max_length=GITHUB_URL_MAX_LENGTH, blank=True)
    about = models.TextField("О себе", max_length=ABOUT_MAX_LENGTH, blank=True)
    favorites = models.ManyToManyField(
        "projects.Project",
        verbose_name="Избранные проекты",
        related_name="interested_users",
        blank=True,
    )
    is_active = models.BooleanField("Активный", default=True)
    is_staff = models.BooleanField("Администратор", default=False)
    date_joined = models.DateTimeField("Дата регистрации", default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        ordering = ["-date_joined", "-id"]

    def __str__(self) -> str:
        return f"{self.name} {self.surname} <{self.email}>"

    @property
    def full_name(self) -> str:
        return f"{self.name} {self.surname}".strip()

    def clean(self):
        super().clean()
        if self.phone:
            self.phone = normalize_phone(self.phone)
        if self.github_url:
            self.github_url = validate_github_url(self.github_url)

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        if self.phone:
            self.phone = normalize_phone(self.phone)
        if not self.avatar:
            self.avatar = generate_default_avatar(self.name)
        super().save(*args, **kwargs)
