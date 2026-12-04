"""Render transparent borderless 16x10 Shared Pixel Canvas SVGs + animated timelapse GIF."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from svg_theme import MONO_FONT, esc, get_palette

W, H = 920, 268
COLS = 16
ROWS = 10
CELL = 20
GAP = 2
GRID_W = COLS * CELL + (COLS - 1) * GAP  # 350
GRID_H = ROWS * CELL + (ROWS - 1) * GAP  # 218
OX = (W - GRID_W) / 2.0  # 285.0
OY = 26.0


def render_canvas_svg(canvas: dict, dark: bool) -> str:
    p = get_palette(dark)
    grid = canvas.get("grid", [])
    last_stroke = canvas.get("last_stroke", {})
    last_coords = {str(c).upper() for c in last_stroke.get("coords", [])}

    colors = {
        1: p["ink"],
        2: "#7D8590" if dark else "#8C959F",
        3: p["accent"],
    }

    labels = []
    # Top column axis A-P
    for c in range(COLS):
        cx = OX + c * (CELL + GAP) + CELL / 2.0
        labels.append(
            f'<text x="{cx:.1f}" y="{OY - 9:.1f}" text-anchor="middle" class="mono" font-size="8.5" fill="{p["muted"]}">{chr(65 + c)}</text>'
        )
    # Left row axis 0-9
    for r in range(ROWS):
        cy = OY + r * (CELL + GAP) + CELL / 2.0 + 3.0
        labels.append(
            f'<text x="{OX - 12:.1f}" y="{cy:.1f}" text-anchor="end" class="mono" font-size="8.5" fill="{p["muted"]}">{r}</text>'
        )

    cells = []
    dot_col = "#1E2430" if dark else "#E1E6EE"
    for r in range(ROWS):
        row = grid[r] if r < len(grid) else [0] * COLS
        for c in range(COLS):
            val = int(row[c]) if c < len(row) else 0
            x = OX + c * (CELL + GAP)
            y = OY + r * (CELL + GAP)
            coord = f"{chr(65 + c)}{r}"

            if val == 0:
                cells.append(f'<circle cx="{x + CELL / 2:.1f}" cy="{y + CELL / 2:.1f}" r="1.15" fill="{dot_col}"/>')
            else:
                fill_col = colors.get(val, p["ink"])
                cls = ' class="moon-px"' if (dark and val == 3) else ""
                delay = f' style="animation-delay:{((r + c) % 5) * 0.45:.2f}s"' if (dark and val == 3) else ""
                rx = "2" if dark else "1"
                cells.append(
                    f'<rect{cls}{delay} x="{x:.1f}" y="{y:.1f}" width="{CELL}" height="{CELL}" rx="{rx}" fill="{fill_col}"/>'
                )

            if coord in last_coords:
                cells.append(
                    f'<rect x="{x - 1.5:.1f}" y="{y - 1.5:.1f}" width="{CELL + 3}" height="{CELL + 3}" rx="2.5" '
                    f'fill="none" stroke="{p["accent_bright"] if dark else p["accent"]}" stroke-width="1.0" opacity="0.85"/>'
                )

    author = str(last_stroke.get("author", "seed"))
    coords_str = ", ".join(str(c) for c in last_stroke.get("coords", []))
    caption = f"last stroke: {coords_str} by @{author}" if coords_str else ""

    css = f".mono {{ font-family: {MONO_FONT}; }}"
    if dark:
        css += (
            "\n@keyframes moonBreath { 0%, 100% { opacity: 0.72; } 50% { opacity: 1.0; } }"
            "\n.moon-px { animation: moonBreath 4.3s ease-in-out infinite; }"
        )

    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="16x10 Shared Monochrome Pixel Canvas">',
            f"<style>{css}</style>",
            "".join(labels),
            "".join(cells),
            f'<text x="{W / 2:.1f}" y="261" text-anchor="middle" class="mono" font-size="9.5" fill="{p["muted"]}">{esc(caption)}</text>',
            "</svg>",
        ]
    )


def render_canvas_timelapse(history: dict, out_path: Path) -> None:
    """Render an animated looping GIF from canvas_history.json."""
    frames_data = history.get("frames", [])
    if not frames_data:
        return

    cell = 18
    gap = 2
    pad = 12
    gw = COLS * cell + (COLS - 1) * gap
    gh = ROWS * cell + (ROWS - 1) * gap
    img_w = gw + pad * 2
    img_h = gh + pad * 2

    bg = (13, 17, 23)
    dot = (30, 36, 48)
    palette_rgb = {
        1: (240, 243, 248),
        2: (125, 133, 144),
        3: (169, 198, 245),
    }

    pil_frames: list[Image.Image] = []
    for entry in frames_data:
        grid = entry.get("grid", [])
        im = Image.new("RGB", (img_w, img_h), bg)
        draw = ImageDraw.Draw(im)
        for r in range(ROWS):
            row = grid[r] if r < len(grid) else [0] * COLS
            for c in range(COLS):
                val = int(row[c]) if c < len(row) else 0
                x0 = pad + c * (cell + gap)
                y0 = pad + r * (cell + gap)
                if val == 0:
                    cx, cy = x0 + cell // 2, y0 + cell // 2
                    draw.ellipse((cx - 1, cy - 1, cx + 1, cy + 1), fill=dot)
                else:
                    col = palette_rgb.get(val, (240, 243, 248))
                    draw.rectangle((x0, y0, x0 + cell - 1, y0 + cell - 1), fill=col)
        pil_frames.append(im.convert("P", palette=Image.Palette.ADAPTIVE, colors=16))

    durations = [420] * max(0, len(pil_frames) - 1) + [1800]
    pil_frames[0].save(
        out_path,
        format="GIF",
        save_all=True,
        append_images=pil_frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )


def generate_canvas(canvas: dict, history: dict, assets_dir: Path) -> None:
    (assets_dir / "canvas-dark.svg").write_text(render_canvas_svg(canvas, dark=True), encoding="utf-8")
    (assets_dir / "canvas-light.svg").write_text(render_canvas_svg(canvas, dark=False), encoding="utf-8")
    render_canvas_timelapse(history, assets_dir / "canvas-timelapse.gif")
