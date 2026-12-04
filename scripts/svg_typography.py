"""Convert text into SVG <path> outlines using the bundled Sorts Mill Goudy font."""

from __future__ import annotations

from pathlib import Path
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

from svg_theme import SERIF_FALLBACK_FONT, esc

FONT_PATH = Path(__file__).resolve().parent / "fonts" / "SortsMillGoudy-Regular.ttf"

_FONT_CACHE: TTFont | None = None
_CMAP_CACHE: dict[int, str] | None = None


def _get_font() -> tuple[TTFont, dict[int, str]]:
    global _FONT_CACHE, _CMAP_CACHE
    if _FONT_CACHE is None:
        _FONT_CACHE = TTFont(str(FONT_PATH))
        _CMAP_CACHE = _FONT_CACHE.getBestCmap() or {}
    assert _CMAP_CACHE is not None
    return _FONT_CACHE, _CMAP_CACHE


def _all_chars_supported(text: str, cmap: dict[int, str]) -> bool:
    for ch in text:
        if ch == " ":
            continue
        if ord(ch) not in cmap:
            return False
    return True


def measure_serif_width(text: str, font_size: float, letter_spacing: float = 0.0) -> float:
    """Measure the exact advance width of text in SVG user units."""
    if not text:
        return 0.0
    font, cmap = _get_font()
    upm = font["head"].unitsPerEm
    scale = font_size / upm
    hmtx = font["hmtx"]
    space_adv = hmtx[cmap[ord(" ")]][0] if ord(" ") in cmap else upm * 0.25

    total = 0.0
    for idx, ch in enumerate(text):
        code = ord(ch)
        if code in cmap:
            adv = hmtx[cmap[code]][0]
        elif ch == " ":
            adv = space_adv
        else:
            adv = upm * 0.65
        total += adv * scale
        if idx < len(text) - 1:
            total += letter_spacing
    return total


def render_serif_path(
    text: str,
    font_size: float,
    x: float,
    y: float,
    align: str = "center",
    letter_spacing: float = 0.0,
    fill: str = "#FFFFFF",
    css_class: str = "",
    opacity: float = 1.0,
) -> str:
    """Render text as crisp vector <path> outlines using Sorts Mill Goudy.

    `y` is treated as the optical vertical baseline.
    Falls back to <text> only if a glyph outside the font's Latin/symbol cmap is used.
    """
    if not text:
        return ""

    font, cmap = _get_font()
    cls_attr = f' class="{esc(css_class)}"' if css_class else ""
    op_attr = f' opacity="{opacity:.3f}"' if opacity < 0.999 else ""

    if not _all_chars_supported(text, cmap):
        anchor = {"left": "start", "center": "middle", "right": "end"}.get(align, "middle")
        ls_attr = f' letter-spacing="{letter_spacing:.2f}"' if letter_spacing else ""
        return (
            f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" '
            f'font-family="{SERIF_FALLBACK_FONT}" font-size="{font_size:.2f}" '
            f'fill="{esc(fill)}"{ls_attr}{cls_attr}{op_attr}>{esc(text)}</text>'
        )

    upm = font["head"].unitsPerEm
    scale = font_size / upm
    glyph_set = font.getGlyphSet()
    hmtx = font["hmtx"]

    total_w = measure_serif_width(text, font_size, letter_spacing)
    if align == "center":
        cursor_x = x - total_w / 2.0
    elif align == "right":
        cursor_x = x - total_w
    else:
        cursor_x = x

    paths: list[str] = []
    # Note: font coordinates have +Y upward, SVG has +Y downward -> scale(s, -s)
    for idx, ch in enumerate(text):
        gname = cmap.get(ord(ch))
        if gname is None:
            cursor_x += (upm * 0.25) * scale + (letter_spacing if idx < len(text) - 1 else 0.0)
            continue

        adv_w = hmtx[gname][0] * scale
        pen = SVGPathPen(glyph_set)
        glyph_set[gname].draw(pen)
        d = pen.getCommands()
        if d:
            paths.append(
                f'<path d="{d}" transform="translate({cursor_x:.2f}, {y:.2f}) scale({scale:.6f}, {-scale:.6f})"/>'
            )
        cursor_x += adv_w
        if idx < len(text) - 1:
            cursor_x += letter_spacing

    return f'<g fill="{esc(fill)}"{cls_attr}{op_attr}>' + "".join(paths) + "</g>"
