"""Валидаторы телефона и ссылки на GitHub.

Требования задания:
* телефон — только `8XXXXXXXXXX` или `+7XXXXXXXXXX`, номера уникальны;
* при сохранении допустимо приводить `8...` к `+7...`;
* ссылка на GitHub должна быть валидной и вести именно на github.com.
"""

from __future__ import annotations

import re
from urllib.parse import urlparse

from django.core.exceptions import ValidationError

PHONE_RE = re.compile(r"^(?:\+7|8)\d{10}$")


def normalize_phone(value: str) -> str:
    """Убрать разделители и привести 8XXXXXXXXXX к +7XXXXXXXXXX."""
    value = re.sub(r"[\s\-()]", "", value or "")
    if value.startswith("8") and len(value) == 11:
        value = "+7" + value[1:]
    if not PHONE_RE.fullmatch(value):
        raise ValidationError(
            "Телефон должен быть в формате 8XXXXXXXXXX или +7XXXXXXXXXX."
        )
    return value


def validate_github_url(value: str) -> str:
    """Проверить, что ссылка валидна и указывает на github.com."""
    value = (value or "").strip()
    if not value:
        return value

    parsed = urlparse(value)
    host = (parsed.hostname or "").lower()

    if parsed.scheme not in {"http", "https"} or not host:
        raise ValidationError("Введите корректную ссылку на GitHub.")
    if host != "github.com" and not host.endswith(".github.com"):
        raise ValidationError("Ссылка должна вести именно на GitHub.")
    return value
