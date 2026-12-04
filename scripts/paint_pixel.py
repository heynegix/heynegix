"""Process a 'Paint Pixel' GitHub issue safely and update canvas, timelapse GIF, and README."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from astronomy import compute_moon_phase
from build import render_preview_html, render_readme
from render_canvas import COLS, ROWS, generate_canvas

COLOR_MAP = {
    "erase": 0,
    "clear": 0,
    "empty": 0,
    "0": 0,
    "ink": 1,
    "white": 1,
    "black": 1,
    "1": 1,
    "silver": 2,
    "gray": 2,
    "grey": 2,
    "2": 2,
    "moonlight": 3,
    "blue": 3,
    "star": 3,
    "3": 3,
}

COLOR_NAMES = {0: "erase", 1: "ink", 2: "silver", 3: "moonlight"}
MAX_COORDS_PER_STROKE = 3
MAX_HISTORY_FRAMES = 80


def _extract_coords(title: str, body: str) -> list[str]:
    text = f"{title or ''}\n{body or ''}"
    found = re.findall(r"\b([A-Pa-p][0-9])\b", text)
    unique: list[str] = []
    for raw in found:
        c = raw.upper()
        if c not in unique:
            unique.append(c)
        if len(unique) >= MAX_COORDS_PER_STROKE:
            break
    return unique


def _extract_color(title: str, body: str) -> int:
    match = re.search(r"###\s*Color\s*\n+([^\n#]+)", body or "", flags=re.IGNORECASE)
    if match:
        token = match.group(1).strip().lower().split()[0]
        if token in COLOR_MAP:
            return COLOR_MAP[token]
    lowered = f"{title or ''} {body or ''}".lower()
    for name, idx in COLOR_MAP.items():
        if re.search(rf"\b{re.escape(name)}\b", lowered):
            return idx
    return 3  # default moonlight


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply visitor pixel stroke to 16x10 Shared Canvas.")
    parser.add_argument("--author", default=os.environ.get("ISSUE_AUTHOR", ""))
    parser.add_argument("--title", default=os.environ.get("ISSUE_TITLE", ""))
    parser.add_argument("--body", default=os.environ.get("ISSUE_BODY", ""))
    parser.add_argument("--reply-file", default="")
    parser.add_argument("--dry-run", action="store_true", help="Validate and preview reply without mutating files.")
    args = parser.parse_args()

    author = re.sub(r"[^A-Za-z0-9_-]", "", (args.author or "").strip()) or "anonymous"
    coords = _extract_coords(args.title, args.body)
    color = _extract_color(args.title, args.body)

    if not coords:
        reply_md = (
            "No valid coordinate found. Please provide up to 3 coordinates between `A0` and `P9` "
            "(for example `H4` or `H4, I4`)."
        )
        if args.reply_file:
            Path(args.reply_file).write_text(reply_md, encoding="utf-8")
        print(reply_md)
        return 0

    canvas_path = ROOT_DIR / "data" / "canvas.json"
    history_path = ROOT_DIR / "data" / "canvas_history.json"
    canvas = json.loads(canvas_path.read_text(encoding="utf-8"))
    history = json.loads(history_path.read_text(encoding="utf-8"))

    grid = [list(row) for row in canvas["grid"]]
    applied: list[str] = []
    for coord in coords:
        col_idx = ord(coord[0]) - 65
        row_idx = int(coord[1])
        if 0 <= col_idx < COLS and 0 <= row_idx < ROWS:
            grid[row_idx][col_idx] = color
            applied.append(coord)

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    color_label = COLOR_NAMES[color]
    reply_md = (
        f"✦ **Canvas updated**\n\n"
        f"- **Coordinates**: `{', '.join(applied)}`\n"
        f"- **Color**: `{color_label}`\n"
        f"- **Artist**: @{author}\n\n"
        "Your stroke is now live on the 16×10 shared canvas and recorded in the timelapse."
    )

    if args.dry_run:
        print(reply_md)
        return 0

    canvas["grid"] = grid
    canvas["last_stroke"] = {
        "author": author,
        "coords": applied,
        "color": color,
        "at": now_iso,
    }
    canvas["total_strokes"] = int(canvas.get("total_strokes", 0)) + 1
    canvas_path.write_text(json.dumps(canvas, indent=2) + "\n", encoding="utf-8")

    frames = history.get("frames", [])
    frames.append({"at": now_iso, "author": author, "grid": grid})
    if len(frames) > MAX_HISTORY_FRAMES:
        # Preserve the very first seed frame plus the most recent (MAX_HISTORY_FRAMES - 1)
        frames = [frames[0]] + frames[-(MAX_HISTORY_FRAMES - 1):]
    history["frames"] = frames
    history_path.write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")

    profile = json.loads((ROOT_DIR / "profile.json").read_text(encoding="utf-8"))
    moon = compute_moon_phase()
    generate_canvas(canvas, history, ROOT_DIR / "assets")
    (ROOT_DIR / "README.md").write_text(render_readme(profile, canvas, moon), encoding="utf-8")
    (ROOT_DIR / "preview.html").write_text(render_preview_html(profile, canvas, moon), encoding="utf-8")

    if args.reply_file:
        Path(args.reply_file).write_text(reply_md, encoding="utf-8")
    print(reply_md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
