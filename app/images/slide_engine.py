from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.images.base import ImageEngine
from app.images.themes import BrandTheme, get_theme
from app.models.image import VisualBrief


class EducationalSlideEngine(ImageEngine):
    """Local CPU slide/illustration renderer for YouTube creator scenes."""

    name = "slide"

    def __init__(
            self,
            width: int = 1920,
            height: int = 1080,
    ):
        self.width = width
        self.height = height

    def generate(
            self,
            brief: VisualBrief,
            output_path: Path,
            *,
            channel_name: str,
            creator_name: str,
            tutorial_title: str,
            scene_number: int,
            scene_count: int,
            scene_title: str,
    ) -> Path:

        theme = get_theme(brief.style)
        image = Image.new("RGB", (self.width, self.height), theme.background)
        draw = ImageDraw.Draw(image)

        fonts = self._load_fonts()
        self._draw_background(draw, theme)
        self._draw_header(
            draw=draw,
            fonts=fonts,
            theme=theme,
            channel_name=channel_name,
            tutorial_title=tutorial_title,
            scene_number=scene_number,
            scene_count=scene_count,
        )
        self._draw_footer(
            draw=draw,
            fonts=fonts,
            theme=theme,
            creator_name=creator_name,
            channel_name=channel_name,
            scene_title=scene_title,
        )

        layout = (brief.layout or "concept").lower()
        content_box = (80, 160, self.width - 80, self.height - 110)

        if layout == "intro":
            self._draw_intro(draw, fonts, theme, brief, content_box, channel_name, creator_name)
        elif layout == "conclusion":
            self._draw_conclusion(draw, fonts, theme, brief, content_box, channel_name)
        elif layout == "code":
            self._draw_code_layout(draw, fonts, theme, brief, content_box)
        elif layout == "split":
            self._draw_split_layout(draw, fonts, theme, brief, content_box)
        elif layout == "grid":
            self._draw_grid_layout(draw, fonts, theme, brief, content_box)
        else:
            self._draw_concept_layout(draw, fonts, theme, brief, content_box)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        image.save(output_path, format="PNG", optimize=True)
        return output_path

    def _load_fonts(self) -> dict[str, ImageFont.FreeTypeFont | ImageFont.ImageFont]:
        candidates = {
            "title": [
                "C:/Windows/Fonts/segoeuib.ttf",
                "C:/Windows/Fonts/arialbd.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            ],
            "body": [
                "C:/Windows/Fonts/segoeui.ttf",
                "C:/Windows/Fonts/arial.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            ],
            "code": [
                "C:/Windows/Fonts/consola.ttf",
                "C:/Windows/Fonts/cour.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
            ],
        }

        sizes = {
            "title": 64,
            "subtitle": 36,
            "body": 34,
            "small": 26,
            "code": 30,
            "badge": 24,
            "brand": 28,
        }

        fonts: dict[str, ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}
        for role, paths in candidates.items():
            loaded = None
            for path in paths:
                if Path(path).exists():
                    loaded = path
                    break

            if role == "title":
                fonts["title"] = self._font(loaded, sizes["title"])
                fonts["subtitle"] = self._font(loaded, sizes["subtitle"])
                fonts["brand"] = self._font(loaded, sizes["brand"])
            elif role == "body":
                fonts["body"] = self._font(loaded, sizes["body"])
                fonts["small"] = self._font(loaded, sizes["small"])
                fonts["badge"] = self._font(loaded, sizes["badge"])
            else:
                fonts["code"] = self._font(loaded, sizes["code"])

        return fonts

    def _font(
            self,
            path: str | None,
            size: int,
    ) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
        if path:
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                pass
        return ImageFont.load_default()

    def _draw_background(
            self,
            draw: ImageDraw.ImageDraw,
            theme: BrandTheme,
    ) -> None:
        # Soft gradient bands for depth without depending on GPU.
        for index in range(0, self.height, 8):
            blend = index / self.height
            color = tuple(
                int(theme.background[i] + (theme.panel[i] - theme.background[i]) * blend * 0.45)
                for i in range(3)
            )
            draw.rectangle((0, index, self.width, index + 8), fill=color)

        draw.ellipse((-200, -180, 520, 420), fill=theme.accent_soft)
        draw.rectangle((0, 0, 18, self.height), fill=theme.accent)
        draw.rectangle((0, 0, self.width, 8), fill=theme.accent)

    def _draw_header(
            self,
            draw: ImageDraw.ImageDraw,
            fonts: dict,
            theme: BrandTheme,
            channel_name: str,
            tutorial_title: str,
            scene_number: int,
            scene_count: int,
    ) -> None:
        draw.rounded_rectangle(
            (60, 40, self.width - 60, 130),
            radius=24,
            fill=theme.panel,
            outline=theme.border,
            width=2,
        )
        draw.text((90, 58), channel_name, font=fonts["brand"], fill=theme.accent)
        draw.text(
            (90, 92),
            self._truncate(tutorial_title, 70),
            font=fonts["small"],
            fill=theme.text_muted,
        )

        badge = f"Scene {scene_number}/{scene_count}"
        badge_width = self._text_width(draw, badge, fonts["badge"]) + 36
        badge_box = (
            self.width - 60 - badge_width,
            68,
            self.width - 90,
            108,
        )
        # Fix badge coords: left, top, right, bottom
        left = self.width - 90 - badge_width
        badge_box = (left, 68, left + badge_width, 108)
        draw.rounded_rectangle(badge_box, radius=18, fill=theme.accent)
        draw.text(
            (left + 18, 76),
            badge,
            font=fonts["badge"],
            fill=theme.background if sum(theme.background) < 400 else theme.text,
        )

    def _draw_footer(
            self,
            draw: ImageDraw.ImageDraw,
            fonts: dict,
            theme: BrandTheme,
            creator_name: str,
            channel_name: str,
            scene_title: str,
    ) -> None:
        y = self.height - 70
        draw.rectangle((60, y - 10, self.width - 60, y - 8), fill=theme.border)
        draw.text(
            (80, y),
            f"{creator_name} · {channel_name}",
            font=fonts["small"],
            fill=theme.text_muted,
        )
        draw.text(
            (self.width - 80 - self._text_width(draw, scene_title, fonts["small"]), y),
            self._truncate(scene_title, 40),
            font=fonts["small"],
            fill=theme.text_muted,
        )

    def _draw_intro(
            self,
            draw: ImageDraw.ImageDraw,
            fonts: dict,
            theme: BrandTheme,
            brief: VisualBrief,
            box: tuple[int, int, int, int],
            channel_name: str,
            creator_name: str,
    ) -> None:
        left, top, right, bottom = box
        draw.rounded_rectangle(
            (left, top, right, bottom),
            radius=28,
            fill=theme.panel,
            outline=theme.border,
            width=2,
        )
        draw.text((left + 60, top + 50), brief.headline, font=fonts["title"], fill=theme.text)

        if brief.subheadline:
            for index, line in enumerate(self._wrap(brief.subheadline, 42)):
                draw.text(
                    (left + 60, top + 150 + index * 48),
                    line,
                    font=fonts["subtitle"],
                    fill=theme.text_muted,
                )

        draw.rounded_rectangle(
            (left + 60, bottom - 180, left + 520, bottom - 90),
            radius=20,
            fill=theme.accent,
        )
        draw.text(
            (left + 90, bottom - 155),
            f"Hosted by {creator_name}",
            font=fonts["body"],
            fill=theme.background if sum(theme.background) < 400 else theme.text,
        )
        draw.text(
            (left + 90, bottom - 115),
            channel_name,
            font=fonts["small"],
            fill=theme.background if sum(theme.background) < 400 else theme.text_muted,
        )

        self._draw_badges(draw, fonts, theme, brief.badges, left + 600, bottom - 180)

    def _draw_conclusion(
            self,
            draw: ImageDraw.ImageDraw,
            fonts: dict,
            theme: BrandTheme,
            brief: VisualBrief,
            box: tuple[int, int, int, int],
            channel_name: str,
    ) -> None:
        left, top, right, bottom = box
        draw.rounded_rectangle(
            (left, top, right, bottom),
            radius=28,
            fill=theme.panel,
            outline=theme.border,
            width=2,
        )
        draw.text((left + 60, top + 40), brief.headline, font=fonts["title"], fill=theme.text)

        y = top + 140
        for bullet in brief.bullets[:5]:
            draw.ellipse((left + 70, y + 10, left + 90, y + 30), fill=theme.accent)
            for index, line in enumerate(self._wrap(bullet, 55)):
                draw.text(
                    (left + 110, y + index * 40),
                    line,
                    font=fonts["body"],
                    fill=theme.text,
                )
            y += max(50, 40 * len(self._wrap(bullet, 55)) + 16)

        cta = brief.callout or f"Like · Subscribe · Watch more on {channel_name}"
        draw.rounded_rectangle(
            (left + 60, bottom - 140, right - 60, bottom - 50),
            radius=22,
            fill=theme.warning,
        )
        draw.text(
            (left + 90, bottom - 115),
            self._truncate(cta, 70),
            font=fonts["subtitle"],
            fill=theme.background if sum(theme.background) < 400 else theme.text,
        )

    def _draw_concept_layout(
            self,
            draw: ImageDraw.ImageDraw,
            fonts: dict,
            theme: BrandTheme,
            brief: VisualBrief,
            box: tuple[int, int, int, int],
    ) -> None:
        left, top, right, bottom = box
        draw.rounded_rectangle(
            (left, top, right, bottom),
            radius=28,
            fill=theme.panel,
            outline=theme.border,
            width=2,
        )
        draw.text((left + 50, top + 35), brief.headline, font=fonts["title"], fill=theme.text)

        if brief.subheadline:
            draw.text(
                (left + 50, top + 115),
                self._truncate(brief.subheadline, 80),
                font=fonts["subtitle"],
                fill=theme.text_muted,
            )

        y = top + 190
        for bullet in brief.bullets[:6]:
            draw.rounded_rectangle(
                (left + 50, y, right - 50, y + 78),
                radius=16,
                fill=theme.panel_alt,
            )
            draw.rectangle((left + 50, y, left + 62, y + 78), fill=theme.accent)
            draw.text(
                (left + 90, y + 22),
                self._truncate(bullet, 70),
                font=fonts["body"],
                fill=theme.text,
            )
            y += 96

        if brief.emphasis:
            draw.text(
                (left + 50, bottom - 70),
                self._truncate(brief.emphasis, 80),
                font=fonts["small"],
                fill=theme.accent,
            )

    def _draw_code_layout(
            self,
            draw: ImageDraw.ImageDraw,
            fonts: dict,
            theme: BrandTheme,
            brief: VisualBrief,
            box: tuple[int, int, int, int],
    ) -> None:
        left, top, right, bottom = box
        mid = left + int((right - left) * 0.42)

        draw.rounded_rectangle(
            (left, top, mid - 20, bottom),
            radius=28,
            fill=theme.panel,
            outline=theme.border,
            width=2,
        )
        draw.text((left + 40, top + 35), brief.headline, font=fonts["subtitle"], fill=theme.text)

        y = top + 110
        for bullet in brief.bullets[:5]:
            draw.ellipse((left + 45, y + 12, left + 65, y + 32), fill=theme.accent)
            for index, line in enumerate(self._wrap(bullet, 28)):
                draw.text(
                    (left + 80, y + index * 36),
                    line,
                    font=fonts["body"],
                    fill=theme.text,
                )
            y += max(55, 36 * len(self._wrap(bullet, 28)) + 18)

        draw.rounded_rectangle(
            (mid, top, right, bottom),
            radius=28,
            fill=theme.code_bg,
            outline=theme.border,
            width=2,
        )
        draw.text((mid + 40, top + 30), "Code", font=fonts["small"], fill=theme.accent)

        code_y = top + 90
        blocks = brief.code_blocks or [{"label": "Example", "code": "int age = 25;"}]
        for block in blocks[:2]:
            label = block.get("label", "Example")
            code = block.get("code", "")
            draw.text((mid + 40, code_y), label, font=fonts["small"], fill=theme.text_muted)
            code_y += 40
            for line in code.splitlines()[:8]:
                draw.text(
                    (mid + 40, code_y),
                    self._truncate(line, 42),
                    font=fonts["code"],
                    fill=theme.success,
                )
                code_y += 40
            code_y += 30

    def _draw_split_layout(
            self,
            draw: ImageDraw.ImageDraw,
            fonts: dict,
            theme: BrandTheme,
            brief: VisualBrief,
            box: tuple[int, int, int, int],
    ) -> None:
        left, top, right, bottom = box
        mid = (left + right) // 2

        draw.text((left, top - 10), brief.headline, font=fonts["subtitle"], fill=theme.text)

        panels = [
            (left, top + 50, mid - 20, bottom, theme.success, "Good / Valid"),
            (mid + 20, top + 50, right, bottom, theme.warning, "Watch out / Invalid"),
        ]

        left_items = brief.bullets[:3] or ["Clear example"]
        right_items = brief.bullets[3:6] or brief.badges[:3] or ["Common mistake"]

        for index, (x1, y1, x2, y2, accent, title) in enumerate(panels):
            draw.rounded_rectangle(
                (x1, y1, x2, y2),
                radius=24,
                fill=theme.panel,
                outline=theme.border,
                width=2,
            )
            draw.rectangle((x1, y1, x1 + 14, y2), fill=accent)
            draw.text((x1 + 40, y1 + 30), title, font=fonts["body"], fill=accent)

            items = left_items if index == 0 else right_items
            y = y1 + 100
            for item in items:
                draw.text(
                    (x1 + 40, y),
                    self._truncate(item, 34),
                    font=fonts["body"],
                    fill=theme.text,
                )
                y += 70

    def _draw_grid_layout(
            self,
            draw: ImageDraw.ImageDraw,
            fonts: dict,
            theme: BrandTheme,
            brief: VisualBrief,
            box: tuple[int, int, int, int],
    ) -> None:
        left, top, right, bottom = box
        draw.text((left, top - 10), brief.headline, font=fonts["subtitle"], fill=theme.text)

        items = brief.bullets[:4] or brief.badges[:4] or ["Point A", "Point B", "Point C", "Point D"]
        while len(items) < 4:
            items.append("")

        width = (right - left - 30) // 2
        height = (bottom - top - 80) // 2
        coords = [
            (left, top + 50),
            (left + width + 30, top + 50),
            (left, top + 50 + height + 30),
            (left + width + 30, top + 50 + height + 30),
        ]

        for item, (x, y) in zip(items, coords):
            draw.rounded_rectangle(
                (x, y, x + width, y + height),
                radius=22,
                fill=theme.panel,
                outline=theme.border,
                width=2,
            )
            draw.ellipse((x + 28, y + 28, x + 58, y + 58), fill=theme.accent)
            for index, line in enumerate(self._wrap(item, 28)[:4]):
                draw.text(
                    (x + 30, y + 90 + index * 40),
                    line,
                    font=fonts["body"],
                    fill=theme.text,
                )

    def _draw_badges(
            self,
            draw: ImageDraw.ImageDraw,
            fonts: dict,
            theme: BrandTheme,
            badges: list[str],
            x: int,
            y: int,
    ) -> None:
        cursor_x = x
        for badge in badges[:4]:
            text = self._truncate(badge, 18)
            width = self._text_width(draw, text, fonts["badge"]) + 36
            draw.rounded_rectangle(
                (cursor_x, y, cursor_x + width, y + 52),
                radius=16,
                fill=theme.panel_alt,
                outline=theme.border,
                width=2,
            )
            draw.text((cursor_x + 18, y + 12), text, font=fonts["badge"], fill=theme.accent)
            cursor_x += width + 16

    def _wrap(self, text: str, max_chars: int) -> list[str]:
        words = text.split()
        if not words:
            return [""]

        lines: list[str] = []
        current = words[0]
        for word in words[1:]:
            candidate = f"{current} {word}"
            if len(candidate) <= max_chars:
                current = candidate
            else:
                lines.append(current)
                current = word
        lines.append(current)
        return lines

    def _truncate(self, text: str, max_chars: int) -> str:
        text = text.strip()
        if len(text) <= max_chars:
            return text
        return text[: max_chars - 1].rstrip() + "…"

    def _text_width(
            self,
            draw: ImageDraw.ImageDraw,
            text: str,
            font: ImageFont.ImageFont,
    ) -> int:
        bbox = draw.textbbox((0, 0), text, font=font)
        return bbox[2] - bbox[0]
