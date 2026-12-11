"""Модель пользователя TeamFinder.

Ключевые требования задания:
* идентификация по email;
* обязательные `name`, `surname`, `phone`, `avatar`;
* аватар генерируется автоматически (первая буква имени на однотонном фоне);
* избранное (`favorites`) — M2M на `Project` (вариант 1).
"""

from __future__ import annotations

import random
import uuid
from io import BytesIO

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.files.base import ContentFile
from django.db import models
from django.utils import timezone

from .validators import normalize_phone, validate_github_url

# Спокойные, но контрастные цвета для заглушек-аватаров.
AVATAR_COLORS = [
    "#3B6EA5",
    "#2E8B7A",
    "#8E5A9E",
    "#B3654A",
    "#4A6FA5",
    "#5B8C3E",
    "#9A6B2F",
    "#456B8C",
    "#7A5C9E",
    "#2F7F6F",
]


def generate_default_avatar(name: str) -> ContentFile:
    """Нарисовать аватар: первая буква имени на однотонном фоне."""
    from PIL import Image, ImageDraw, ImageFont

    size = 256
    letter = (name or "U").strip()[:1].upper() or "U"
    background = random.choice(AVATAR_COLORS)

    image = Image.new("RGB", (size, size), background)
    draw = ImageDraw.Draw(image)

    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 150)
    except OSError:
        font = ImageFont.load_default(size=150)

    bbox = draw.textbbox((0, 0), letter, font=font)
    width = bbox[2] - bbox[0]
    height = bbox[3] - bbox[1]
    x = (size - width) / 2 - bbox[0]
    y = (size - height) / 2 - bbox[1]
    draw.text((x, y), letter, fill="#FFFFFF", font=font)

    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=f"avatar_{uuid.uuid4()}.png")


class UserManager(BaseUserManager):
    """Менеджер пользователей с email вместо username."""

    use_in_migrations = True

    def _create_user(self, email: str, password: str | None, **extra_fields):
        if not email:
            raise ValueError("Пользователь должен иметь email")
        email = self.normalize_email(email).strip().lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email: str, password: str | None = None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email: str, password: str | None = None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Суперпользователь должен иметь is_staff=True")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Суперпользователь должен иметь is_superuser=True")
        return self._create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("Email", unique=True)
    name = models.CharField("Имя", max_length=124)
    surname = models.CharField("Фамилия", max_length=124)
    avatar = models.ImageField(
        "Аватар",
        upload_to="avatars/",
        blank=True,
        help_text="Если не загрузить файл, будет сгенерирована заглушка.",
    )
    phone = models.CharField(
        "Телефон",
        max_length=12,
        unique=True,
        blank=True,
        null=True,
        help_text="Формат: 8XXXXXXXXXX или +7XXXXXXXXXX",
    )
    github_url = models.URLField("Ссылка на GitHub", max_length=200, blank=True)
    about = models.TextField("О себе", max_length=256, blank=True)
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
        ordering = ["id"]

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
        # Аватар генерируется перед сохранением в БД.
        if not self.avatar:
            self.avatar = generate_default_avatar(self.name)
        super().save(*args, **kwargs)
