"""Single source of truth for the interface look (HCI: consistency).

All screens take colours, fonts and sizes from here, so every panel, button
and label in the game looks and behaves the same way.
"""
from ursina import color

from game.config import PALETTE


def c(name, alpha=1.0):
    r, g, b = PALETTE[name]
    return color.rgba(r / 255, g / 255, b / 255, alpha)


FONT_HEAD = "assets/fonts/Rajdhani-SemiBold.ttf"
FONT_HEAD_MED = "assets/fonts/Rajdhani-Medium.ttf"
FONT_MONO = "assets/fonts/ShareTechMono-Regular.ttf"
FONT_BODY = None   # Ursina default (Open Sans) – most readable for paragraphs

# Base text scales (multiplied by the user's text-size setting)
SIZE_TITLE = 3.2
SIZE_H1 = 2.1
SIZE_H2 = 1.5
SIZE_BODY = 1.08
SIZE_SMALL = 0.92

PANEL = c("panel", 0.94)
PANEL_LIGHT = c("navy", 0.96)
PANEL_EDGE = c("panel_edge", 1.0)
OVERLAY = c("bg_deep", 0.72)
TEXT = c("text")
TEXT_DIM = c("text_dim")
ACCENT = c("accent")
ACCENT_WARM = c("accent_warm")
SUCCESS = c("success")
DANGER = c("danger")

CATEGORY_COLORS = {
    "document": c("accent_warm"),
    "physical": c("success"),
    "digital": c("accent"),
    "testimony": color.rgba(200 / 255, 150 / 255, 1, 1),
}
CATEGORY_LABELS = {
    "document": "DOCUMENT",
    "physical": "PHYSICAL",
    "digital": "DIGITAL",
    "testimony": "TESTIMONY",
}

text_scale = {"value": 1.0}


def ts(base):
    """Scale a text size by the user's text-size setting."""
    return base * text_scale["value"]
