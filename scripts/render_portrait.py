"""Generate executable PNG + Python ZIP polyglot portraits with TrueColor ANSI art & secret message."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

from avatar_prep import LEFT_EYE_STAR_UV, RIGHT_EYE_STAR_UV, get_avatar_rgba


def _build_static_png_bytes(size: int = 320) -> bytes:
    """Build a crisp static quantized transparent PNG of the real original illustration."""
    base = get_avatar_rgba(size).quantize(colors=96, method=Image.Quantize.FASTOCTREE)
    buf = io.BytesIO()
    base.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _render_ansi_art_lines(cols: int = 44) -> list[str]:
    """Convert the real extracted avatar into crisp 24-bit TrueColor half-block ('▀') ANSI art."""
    rows_px = cols  # square 1:1 source -> 22 terminal rows of 44 cols
    im = get_avatar_rgba(rows_px)
    arr = np.array(im)  # (H, W, 4)

    # Tint the exact bright eye-star regions with Moonlight Silver-Blue for subtle terminal detail
    lx, ly = int(LEFT_EYE_STAR_UV[0] * cols), int(LEFT_EYE_STAR_UV[1] * cols)
    rx, ry = int(RIGHT_EYE_STAR_UV[0] * cols), int(RIGHT_EYE_STAR_UV[1] * cols)
    for y in range(rows_px):
        for x in range(cols):
            if arr[y, x, 3] > 128 and arr[y, x, :3].mean() > 175:
                if (abs(x - lx) <= 1 and abs(y - ly) <= 2) or (abs(x - rx) <= 1 and abs(y - ry) <= 2):
                    arr[y, x, 0] = 169
                    arr[y, x, 1] = 198
                    arr[y, x, 2] = 245

    lines: list[str] = []
    for y in range(0, rows_px - 1, 2):
        parts: list[str] = ["  "]
        for x in range(cols):
            r1, g1, b1, a1 = [int(v) for v in arr[y, x]]
            r2, g2, b2, a2 = [int(v) for v in arr[y + 1, x]]
            top_on = a1 >= 96
            bot_on = a2 >= 96
            if not top_on and not bot_on:
                parts.append("\x1b[0m ")
            elif top_on and not bot_on:
                parts.append(f"\x1b[0m\x1b[38;2;{r1};{g1};{b1}m▀")
            elif not top_on and bot_on:
                parts.append(f"\x1b[0m\x1b[38;2;{r2};{g2};{b2}m▄")
            else:
                parts.append(f"\x1b[38;2;{r1};{g1};{b1};48;2;{r2};{g2};{b2}m▀")
        parts.append("\x1b[0m")
        lines.append("".join(parts))
    return lines


def _build_main_py(profile: dict) -> str:
    ansi_lines = _render_ansi_art_lines(44)
    meta = {
        "display_name": str(profile.get("display_name", "YOUR_NAME")),
        "handle_label": str(profile.get("handle_label", "@YOUR_USERNAME")),
        "meta_line": str(profile.get("meta_line", "")),
        "secret_message": [str(s) for s in profile.get("secret_message", [])],
        "pulse_worker_url": str(profile.get("pulse_worker_url", "")).strip().rstrip("/"),
        "x_handle": str(profile.get("x_handle", "")).lstrip("@"),
    }
    payload_json = json.dumps({"ansi": ansi_lines, "meta": meta}, ensure_ascii=False)

    return f'''"""Executable polyglot payload hidden inside portrait-{{dark,light}}.png."""
import json
import os
import sys
import time
import urllib.request

PAYLOAD = {payload_json!r}

def _enable_vt():
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if os.name == "nt":
        try:
            import ctypes
            k32 = ctypes.windll.kernel32
            h = k32.GetStdHandle(-11)
            mode = ctypes.c_ulong()
            if k32.GetConsoleMode(h, ctypes.byref(mode)):
                k32.SetConsoleMode(h, mode.value | 0x0004)
        except Exception:
            pass

def _fetch_live_vital(worker_url):
    if not worker_url:
        return None
    try:
        req = urllib.request.Request(worker_url + "/status.json", headers={{"User-Agent": "nocturnal-polyglot"}})
        with urllib.request.urlopen(req, timeout=2.0) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None

def main():
    _enable_vt()
    data = json.loads(PAYLOAD)
    ansi = data["ansi"]
    meta = data["meta"]
    delay = 0.0 if ("--no-delay" in sys.argv or not sys.stdout.isatty()) else 0.016

    silver = "\\x1b[38;2;169;198;245m"
    bright = "\\x1b[38;2;240;243;248m"
    muted = "\\x1b[38;2;125;133;144m"
    reset = "\\x1b[0m"

    print()
    for line in ansi:
        print(line)
        if delay:
            time.sleep(delay)

    print()
    print(f"  {{silver}}✦{{reset}}  {{bright}}{{meta['display_name']}}{{reset}}  {{muted}}{{meta['handle_label']}}{{reset}}")
    if meta.get("meta_line"):
        print(f"     {{muted}}{{meta['meta_line']}}{{reset}}")
    print(f"  {{muted}}{{'─' * 44}}{{reset}}")
    for line in meta.get("secret_message", []):
        print(f"  {{bright}}{{line}}{{reset}}")

    live = _fetch_live_vital(meta.get("pulse_worker_url", ""))
    if live:
        st = live.get("status", "unknown")
        lang = live.get("lang", "")
        kpm = live.get("kpm", 0)
        lt = live.get("local_time", "")
        print(f"  {{silver}}● live vital:{{reset}} {{bright}}{{st}} {{lang}} · {{kpm}} kpm · {{lt}}{{reset}}")

    if meta.get("x_handle"):
        print(f"  {{muted}}x: https://x.com/{{meta['x_handle']}}{{reset}}")
    print()

if __name__ == "__main__":
    main()
'''


def _wrap_polyglot(png_bytes: bytes, main_py: str) -> bytes:
    buf = io.BytesIO(png_bytes)
    buf.seek(0, io.SEEK_END)
    with zipfile.ZipFile(buf, "a", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("__main__.py", main_py)
    return buf.getvalue()


def generate_portrait(profile: dict, assets_dir: Path) -> None:
    main_py = _build_main_py(profile)
    static_png = _build_static_png_bytes(320)
    polyglot = _wrap_polyglot(static_png, main_py)
    (assets_dir / "portrait-dark.png").write_bytes(polyglot)
    (assets_dir / "portrait-light.png").write_bytes(polyglot)
