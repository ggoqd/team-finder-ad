"""Генерация аватара-заглушки."""

from __future__ import annotations

import random
import uuid
from io import BytesIO

from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont

from team_finder.constants import (
    AVATAR_COLORS,
    AVATAR_FALLBACK_LETTER,
    AVATAR_FILE_PREFIX,
    AVATAR_FONT_FILE,
    AVATAR_FONT_RATIO,
    AVATAR_LETTER_FILL,
    AVATAR_SIZE,
    AVATAR_TEXT_ANCHOR,
)


def _fit_font(letter: str, max_side: int) -> ImageFont.FreeTypeFont:
    """Подобрать размер шрифта под габариты буквы."""
    size = int(max_side * AVATAR_FONT_RATIO)
    while size > 1:
        try:
            font = ImageFont.truetype(AVATAR_FONT_FILE, size)
        except OSError:
            return ImageFont.load_default(size=size)
        bbox = font.getbbox(letter)
        if max(bbox[2] - bbox[0], bbox[3] - bbox[1]) <= max_side * 0.9:
            return font
        size -= 4
    return ImageFont.load_default(size=1)


def generate_default_avatar(name: str) -> ContentFile:
    """Нарисовать аватар: первая буква имени на однотонном фоне."""
    letter = (name or "").strip()[:1].upper() or AVATAR_FALLBACK_LETTER
    background = random.choice(AVATAR_COLORS)

    image = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), background)
    draw = ImageDraw.Draw(image)

    font = _fit_font(letter, AVATAR_SIZE)
    center = AVATAR_SIZE / 2
    draw.text(
        (center, center),
        letter,
        fill=AVATAR_LETTER_FILL,
        font=font,
        anchor=AVATAR_TEXT_ANCHOR,
    )

    buffer = BytesIO()
    image.save(buffer, format="PNG")
    filename = f"{AVATAR_FILE_PREFIX}_{uuid.uuid4()}.png"
    return ContentFile(buffer.getvalue(), name=filename)
