"""Plot theming. Reads shared/style.toml and applies values to matplotlib.

Usage:
    from lib.theme import apply_theme, PALETTE
    apply_theme()
    plt.plot(x, y, color=PALETTE["primary"])
"""

from __future__ import annotations

import tomllib
from pathlib import Path

import matplotlib.pyplot as plt

from lib.paths import SHARED

_STYLE_PATH: Path = SHARED / "style.toml"


def _load_style() -> dict:
    with open(_STYLE_PATH, "rb") as f:
        return tomllib.load(f)


STYLE: dict = _load_style()
PALETTE: dict[str, str] = STYLE["colors"]


def apply_theme() -> None:
    """Apply project plotting defaults to matplotlib."""
    fig = STYLE["figure"]
    fonts = STYLE["fonts"]
    plt.rcParams.update(
        {
            "font.family":    fonts["family"],
            "font.size":      fonts["size_body"],
            "axes.titlesize": fonts["size_title"],
            "figure.dpi":     fig["dpi"],
            "figure.figsize": (fig["width_inches"], fig["width_inches"] * 0.75),
        }
    )
