from dataclasses import dataclass


@dataclass(frozen=True)
class BrandTheme:
    background: tuple[int, int, int]
    panel: tuple[int, int, int]
    panel_alt: tuple[int, int, int]
    accent: tuple[int, int, int]
    accent_soft: tuple[int, int, int]
    warning: tuple[int, int, int]
    success: tuple[int, int, int]
    text: tuple[int, int, int]
    text_muted: tuple[int, int, int]
    code_bg: tuple[int, int, int]
    border: tuple[int, int, int]


THEMES = {
    "flat_illustration": BrandTheme(
        background=(11, 18, 32),
        panel=(18, 28, 48),
        panel_alt=(24, 38, 64),
        accent=(32, 211, 194),
        accent_soft=(20, 120, 130),
        warning=(245, 165, 36),
        success=(74, 222, 128),
        text=(240, 245, 255),
        text_muted=(160, 176, 200),
        code_bg=(8, 14, 26),
        border=(40, 60, 90),
    ),
    "infographic": BrandTheme(
        background=(15, 23, 42),
        panel=(30, 41, 59),
        panel_alt=(51, 65, 85),
        accent=(56, 189, 248),
        accent_soft=(14, 116, 144),
        warning=(251, 146, 60),
        success=(52, 211, 153),
        text=(248, 250, 252),
        text_muted=(148, 163, 184),
        code_bg=(2, 6, 23),
        border=(71, 85, 105),
    ),
    "whiteboard": BrandTheme(
        background=(248, 250, 252),
        panel=(255, 255, 255),
        panel_alt=(241, 245, 249),
        accent=(14, 116, 144),
        accent_soft=(125, 211, 252),
        warning=(217, 119, 6),
        success=(22, 163, 74),
        text=(15, 23, 42),
        text_muted=(71, 85, 105),
        code_bg=(241, 245, 249),
        border=(203, 213, 225),
    ),
    "code_focus": BrandTheme(
        background=(10, 12, 18),
        panel=(22, 27, 34),
        panel_alt=(33, 38, 45),
        accent=(126, 231, 135),
        accent_soft=(63, 185, 80),
        warning=(255, 166, 87),
        success=(126, 231, 135),
        text=(230, 237, 243),
        text_muted=(139, 148, 158),
        code_bg=(13, 17, 23),
        border=(48, 54, 61),
    ),
}


def get_theme(style: str) -> BrandTheme:
    return THEMES.get(style, THEMES["flat_illustration"])
