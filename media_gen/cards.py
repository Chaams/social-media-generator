"""Render a text card: a headline, a body, a footer, on a controlled background.

No AI, no stock photo, no randomness. The same content produces the same file
on every machine, which is what makes a visual diff possible later.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from .fonts import load_font

RGB = tuple[int, int, int]


@dataclass(frozen=True)
class Palette:
    top: RGB = (26, 28, 34)
    bottom: RGB = (9, 10, 13)
    ink: RGB = (243, 243, 245)
    muted: RGB = (148, 152, 161)
    accent: RGB = (232, 122, 40)


DEFAULT_PALETTE = Palette()


@dataclass(frozen=True)
class Card:
    headline: str
    body: str = ""
    footer: str = ""
    index: str = ""
    width: int = 1080
    height: int = 1350
    palette: Palette = DEFAULT_PALETTE
    background: str | None = None
    font_dir: str | None = None


def render_card(card: Card, out: str | Path) -> Path:
    image = _background(card)
    draw = ImageDraw.Draw(image)
    palette = card.palette
    width, height = card.width, card.height

    margin = max(24, round(width * 0.085))
    inner = width - 2 * margin

    bar_w = max(6, round(width * 0.009))
    bar_h = max(28, round(width * 0.052))
    draw.rectangle([margin, margin, margin + bar_w, margin + bar_h], fill=palette.accent)

    meta_size = max(12, round(width * 0.028))
    meta_font = load_font(meta_size, bold=True, font_dir=card.font_dir)
    if card.index:
        draw.text(
            (margin + bar_w + round(width * 0.018), margin + round(width * 0.004)),
            card.index,
            font=meta_font,
            fill=palette.accent,
        )

    footer_size = max(12, round(width * 0.026))
    footer_font = load_font(footer_size, bold=False, font_dir=card.font_dir)
    footer_block = round(footer_size * 2.3) if card.footer else 0

    top = margin + bar_h + round(height * 0.05)
    available = height - top - footer_block - margin
    headline_budget = int(available * 0.60)
    body_budget = int(available * 0.38)

    headline_font, headline_lines, line_h = _fit(
        card.headline, inner, headline_budget, round(width * 0.082), True, card.font_dir, 1.12
    )
    y = top
    for line in headline_lines:
        draw.text((margin, y), line, font=headline_font, fill=palette.ink)
        y += line_h

    if card.body.strip():
        y += round(width * 0.028)
        body_font, body_lines, body_h = _fit(
            card.body, inner, body_budget, round(width * 0.038), False, card.font_dir, 1.42
        )
        for line in body_lines:
            draw.text((margin, y), line, font=body_font, fill=palette.muted)
            y += body_h

    if card.footer:
        rule_y = height - margin - footer_block
        draw.line(
            [margin, rule_y, width - margin, rule_y],
            fill=_mix(palette.muted, palette.bottom, 0.55),
            width=max(1, round(width * 0.0016)),
        )
        draw.text(
            (margin, rule_y + round(footer_size * 0.6)),
            card.footer.upper(),
            font=footer_font,
            fill=palette.muted,
        )

    target = Path(out)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.suffix.lower() in {".jpg", ".jpeg"}:
        image.convert("RGB").save(
            target, "JPEG", quality=92, optimize=True, progressive=True
        )
    else:
        image.save(target, "PNG", optimize=True)
    return target


def _fit(
    text: str,
    max_width: int,
    max_height: int,
    base_size: int,
    bold: bool,
    font_dir: str | None,
    line_ratio: float,
    min_size: int = 14,
):
    """Shrink the font until the block fits. A headline that overflows is a bug."""
    size = max(min_size, base_size)
    while True:
        font = load_font(size, bold=bold, font_dir=font_dir)
        lines = _wrap(text, font, max_width)
        line_h = round(size * line_ratio)
        if len(lines) * line_h <= max_height or size <= min_size:
            return font, lines, line_h
        size = max(min_size, round(size * 0.94))


def _wrap(text: str, font, max_width: int) -> list[str]:
    words = text.split()
    if not words:
        return []

    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        trial = f"{current} {word}"
        if font.getlength(trial) <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)

    return [piece for line in lines for piece in _split_long(line, font, max_width)]


def _split_long(line: str, font, max_width: int) -> list[str]:
    if font.getlength(line) <= max_width:
        return [line]
    pieces: list[str] = []
    current = ""
    for char in line:
        if font.getlength(current + char) > max_width and current:
            pieces.append(current)
            current = char
        else:
            current += char
    if current:
        pieces.append(current)
    return pieces


def _background(card: Card) -> Image.Image:
    width, height = card.width, card.height
    if card.background:
        photo = Image.open(card.background).convert("RGB")
        photo = ImageOps.fit(photo, (width, height), Image.LANCZOS)
        return Image.blend(photo, Image.new("RGB", (width, height), (0, 0, 0)), 0.62)
    return _gradient(width, height, card.palette.top, card.palette.bottom)


def _gradient(width: int, height: int, top: RGB, bottom: RGB) -> Image.Image:
    column = Image.new("RGB", (1, height))
    pixels = column.load()
    for y in range(height):
        ratio = y / max(1, height - 1)
        pixels[0, y] = tuple(  # type: ignore[index]
            round(top[channel] + (bottom[channel] - top[channel]) * ratio)
            for channel in range(3)
        )
    return column.resize((width, height), Image.BILINEAR)


def _mix(a: RGB, b: RGB, ratio: float) -> RGB:
    return tuple(round(a[i] + (b[i] - a[i]) * ratio) for i in range(3))  # type: ignore[return-value]
