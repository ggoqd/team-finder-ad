"""Константы проекта."""

from __future__ import annotations

from enum import StrEnum

NAME_MAX_LENGTH = 124
SURNAME_MAX_LENGTH = 124
PHONE_MAX_LENGTH = 12
ABOUT_MAX_LENGTH = 256
PROJECT_NAME_MAX_LENGTH = 200
PROJECT_STATUS_MAX_LENGTH = 6
GITHUB_URL_MAX_LENGTH = 500

# В форме длиннее, чем в модели: ввод может быть с пробелами и дефисами.
PHONE_FORM_MAX_LENGTH = 32

PASSWORD_MIN_LENGTH = 8

PAGINATION_PAGE_SIZE = 12

AVATAR_SIZE = 256
AVATAR_TEXT_ANCHOR = "mm"
AVATAR_LETTER_FILL = "#FFFFFF"
AVATAR_FONT_FILE = "DejaVuSans-Bold.ttf"
AVATAR_FILE_PREFIX = "avatar"
AVATAR_FONT_RATIO = 1.0
AVATAR_FALLBACK_LETTER = "U"


class AvatarColor(StrEnum):
    BLUE = "#3B6EA5"
    PETROL = "#2E8B7A"
    PURPLE = "#8E5A9E"
    CLAY = "#B3654A"
    INDIGO = "#4A6FA5"
    OLIVE = "#5B8C3E"
    BRONZE = "#9A6B2F"
    STEEL = "#456B8C"
    VIOLET = "#7A5C9E"
    TEAL = "#2F7F6F"


AVATAR_COLORS = [color.value for color in AvatarColor]
