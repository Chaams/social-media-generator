"""Find a font that exists, and say plainly when none does.

Pillow does not ship a font. Falling back to the built-in bitmap font would
make the output look broken without explaining why, so the failure is loud.
"""

from __future__ import annotations

import os
import sys
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

_WINDOWS = Path(r"C:\Windows\Fonts")
_LINUX = Path("/usr/share/fonts")
_MACOS = Path("/System/Library/Fonts")

_REGULAR = [
    _WINDOWS / "segoeui.ttf",
    _WINDOWS / "arial.ttf",
    _LINUX / "truetype/dejavu/DejaVuSans.ttf",
    _LINUX / "truetype/liberation/LiberationSans-Regular.ttf",
    _MACOS / "Supplemental/Arial.ttf",
]

_BOLD = [
    _WINDOWS / "segoeuib.ttf",
    _WINDOWS / "arialbd.ttf",
    _LINUX / "truetype/dejavu/DejaVuSans-Bold.ttf",
    _LINUX / "truetype/liberation/LiberationSans-Bold.ttf",
    _MACOS / "Supplemental/Arial Bold.ttf",
]


class FontError(RuntimeError):
    pass


def _candidates(bold: bool, font_dir: str | None) -> list[Path]:
    names = ["DejaVuSans-Bold.ttf", "NotoSans-Bold.ttf"] if bold else [
        "DejaVuSans.ttf",
        "NotoSans-Regular.ttf",
    ]
    extra: list[Path] = []
    if font_dir:
        extra = [Path(font_dir) / name for name in names]
    return extra + (_BOLD if bold else _REGULAR)


@lru_cache(maxsize=64)
def _resolve(size: int, bold: bool, font_dir: str | None) -> str:
    tried: list[str] = []
    for path in _candidates(bold, font_dir):
        tried.append(str(path))
        if path.is_file():
            return str(path)
    raise FontError(
        "no usable font found. Tried:\n  "
        + "\n  ".join(tried)
        + "\nPass --font-dir with a folder containing DejaVuSans.ttf and DejaVuSans-Bold.ttf."
    )


def load_font(size: int, *, bold: bool = False, font_dir: str | None = None) -> ImageFont.FreeTypeFont:
    path = _resolve(size, bold, font_dir)
    try:
        return ImageFont.truetype(path, size)
    except OSError as exc:  # pragma: no cover - defensive
        raise FontError(f"cannot open font {path}: {exc}") from exc


def has_raqm() -> bool:
    from PIL import features

    return bool(features.check("raqm"))


def warn_if_unshapable(text: str) -> str | None:
    """Arabic and other complex scripts need libraqm. Say so instead of drawing mush."""
    if has_raqm():
        return None
    if any("\u0600" <= char <= "\u06ff" for char in text):
        if sys.stderr.isatty() or os.environ.get("MEDIA_GEN_QUIET") != "1":
            return (
                "warning: this Pillow build has no libraqm, so Arabic letters will be "
                "drawn isolated and left-to-right. Install Pillow with raqm, or pass "
                "an already-shaped image."
            )
    return None
