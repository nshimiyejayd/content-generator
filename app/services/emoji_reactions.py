from __future__ import annotations

from pathlib import Path

import numpy as np
from moviepy import ImageClip, vfx
from PIL import Image, ImageDraw, ImageFont


DEFAULT_EMOJIS = ["🔥", "👏", "❤️", "✨", "💯", "🙌", "😍", "⚡"]


def build_emoji_reaction_clips(
        *,
        beat_times: list[float],
        duration: float,
        width: int,
        height: int,
        emojis: list[str] | None = None,
        max_reactions: int = 8,
        reaction_duration: float = 1.25,
        font_size: int = 84,
        seed: int = 7,
) -> list[ImageClip]:
    """Create floating emoji reaction overlays timed to beat onsets."""

    if not beat_times or duration <= 0 or max_reactions <= 0:
        return []

    palette = emojis or DEFAULT_EMOJIS
    rng = np.random.default_rng(seed)

    # Prefer mid-scene beats so reactions feel lively but not spammy
    usable = [
        beat for beat in beat_times
        if 0.6 <= beat <= max(duration - reaction_duration - 0.2, 0.6)
    ]
    if not usable:
        usable = beat_times[:max_reactions]

    if len(usable) > max_reactions:
        indices = np.linspace(0, len(usable) - 1, max_reactions)
        selected = [usable[int(round(index))] for index in indices]
    else:
        selected = usable

    clips: list[ImageClip] = []
    for index, start in enumerate(selected):
        emoji = palette[index % len(palette)]
        frame = _render_emoji_rgba(emoji, font_size=font_size)
        if frame is None:
            continue

        x = int(rng.integers(int(width * 0.08), int(width * 0.82)))
        y_start = int(height * 0.72)
        y_end = int(height * 0.28 + rng.integers(0, int(height * 0.12)))
        life = min(reaction_duration, max(duration - start, 0.4))

        rgb = frame[:, :, :3]
        alpha = frame[:, :, 3].astype("float32") / 255.0
        clip = ImageClip(rgb).with_duration(life)
        mask = ImageClip(alpha, is_mask=True).with_duration(life)
        clip = clip.with_mask(mask)

        def _position(
                time: float,
                *,
                _x=x,
                _y0=y_start,
                _y1=y_end,
                _life=life,
        ):
            progress = min(max(time / _life, 0.0), 1.0)
            eased = 1.0 - (1.0 - progress) ** 2
            y = int(_y0 + (_y1 - _y0) * eased)
            return (_x, y)

        clip = clip.with_position(_position)
        clip = clip.with_start(start)
        clip = clip.with_effects(
            [
                vfx.FadeIn(min(0.12, life / 4)),
                vfx.FadeOut(min(0.35, life / 3)),
            ]
        )
        clips.append(clip)

    return clips


def _render_emoji_rgba(emoji: str, font_size: int) -> np.ndarray | None:
    size = font_size + 24
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    font = _load_emoji_font(font_size)
    if font is None:
        return None

    bbox = draw.textbbox((0, 0), emoji, font=font, embedded_color=True)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    x = (size - text_w) // 2 - bbox[0]
    y = (size - text_h) // 2 - bbox[1]

    try:
        draw.text(
            (x, y),
            emoji,
            font=font,
            embedded_color=True,
        )
    except TypeError:
        # Older Pillow builds may not support embedded_color
        draw.text((x, y), emoji, font=font, fill=(255, 255, 255, 255))

    return np.array(canvas)


def _load_emoji_font(size: int) -> ImageFont.ImageFont | None:
    candidates = [
        "C:/Windows/Fonts/seguiemj.ttf",
        "C:/Windows/Fonts/Seguiemj.ttf",
        "C:/Windows/Fonts/seguisym.ttf",
        "/System/Library/Fonts/Apple Color Emoji.ttc",
        "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
    ]
    for path in candidates:
        if not Path(path).exists():
            continue
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue
    return None
