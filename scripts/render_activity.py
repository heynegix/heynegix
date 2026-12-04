"""Render transparent borderless Activity diagram: Twin-Lens Dial + 56-Day Hairline Lightcurve."""

from __future__ import annotations

import math
from pathlib import Path

from astronomy import compute_moon_phase, moon_disc_svg
from svg_theme import MONO_FONT, esc, get_palette, star4_path
from svg_typography import render_serif_path

W, H = 920, 250


def render_activity(activity: dict, dark: bool) -> str:
    p = get_palette(dark)
    hourly = activity.get("hourly_counts", [0] * 24)
    if len(hourly) != 24:
        hourly = [0] * 24
    max_h = max(1, max(hourly))
    nocturnal_pct = int(activity.get("nocturnal_pct", 0))
    peak_hour = int(activity.get("peak_hour", 0))
    tz_label = str(activity.get("timezone_label", "JST"))
    total_90d = int(activity.get("total_commits_90d", 0))
    public_repos = int(activity.get("public_repos", 0))

    lcx, rcx, cy, r = 164.0, 388.0, 120.0, 74.0

    # Left Lens: 24-hour radial dial
    spokes: list[str] = []
    nocturnal_hours = {20, 21, 22, 23, 0, 1, 2, 3, 4, 5}
    for hr in range(24):
        ang = math.radians(-90.0 + hr * 15.0)
        ratio = hourly[hr] / max_h
        r_in = 30.0
        r_out = r_in + 5.0 + ratio * 31.0
        x1, y1 = lcx + r_in * math.cos(ang), cy + r_in * math.sin(ang)
        x2, y2 = lcx + r_out * math.cos(ang), cy + r_out * math.sin(ang)
        is_night = hr in nocturnal_hours
        col = p["accent"] if is_night else p["muted"]
        op = "0.95" if is_night else "0.45"
        sw = "2.6" if is_night else "1.6"
        spokes.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{col}" stroke-width="{sw}" stroke-linecap="round" opacity="{op}"/>'
        )
        if hr == peak_hour:
            sx, sy = lcx + (r_out + 6.5) * math.cos(ang), cy + (r_out + 6.5) * math.sin(ang)
            spokes.append(f'<path d="{star4_path(sx, sy, 3.6, 0.75, 1.35)}" fill="{p["accent_bright"] if dark else p["accent"]}"/>')

    hour_labels = (
        f'<text x="{lcx}" y="{cy - r - 9}" text-anchor="middle" class="mono" font-size="9" fill="{p["muted"]}">00</text>'
        f'<text x="{lcx + r + 13}" y="{cy + 14}" text-anchor="middle" class="mono" font-size="9" fill="{p["muted"]}">06</text>'
        f'<text x="{lcx}" y="{cy + r + 15}" text-anchor="middle" class="mono" font-size="9" fill="{p["muted"]}">12</text>'
        f'<text x="{lcx - r - 14}" y="{cy + 14}" text-anchor="middle" class="mono" font-size="9" fill="{p["muted"]}">18</text>'
    )

    moon = compute_moon_phase()
    mini_moon = moon_disc_svg(
        lcx,
        cy,
        13.0,
        float(moon["phase_fraction"]),
        p["accent_bright"] if dark else p["accent"],
        p["canvas"],
        p["hairline"],
    )

    # Right Lens: Nocturnal ratio gauge
    gauge_r = 60.0
    circ = 2.0 * math.pi * gauge_r
    arc_len = circ * max(0.02, min(1.0, nocturnal_pct / 100.0))
    pct_svg = render_serif_path(
        f"{nocturnal_pct}%",
        font_size=30.0,
        x=rcx,
        y=cy + 6.0,
        align="center",
        letter_spacing=0.4,
        fill=p["ink"],
    )

    # Eyeglass Bridge + subtle temple hints (slightly above midline to clear 06h/18h labels)
    bridge = f'<path d="M {lcx + r - 1} {cy - 8} Q 276 {cy - 28} {rcx - r + 1} {cy - 8}" fill="none" stroke="{p["ink"]}" stroke-width="1.35" opacity="0.55"/>'
    temples = (
        f'<line x1="42" y1="{cy - 8}" x2="{lcx - r + 1}" y2="{cy - 8}" stroke="{p["hairline"]}" stroke-width="1.0"/>'
        f'<line x1="{rcx + r - 1}" y1="{cy - 8}" x2="484" y2="{cy - 8}" stroke="{p["hairline"]}" stroke-width="1.0"/>'
    )
    bridge_dot = ""
    if dark:
        bridge_dot = f'<circle class="bridge-dot" cx="242" cy="{cy - 14}" r="2.1" fill="{p["accent_bright"]}"/>'

    # Right panel: 56-day pure hairline lightcurve (zero heavy fill)
    counts = activity.get("daily_counts_56d", [1] * 56)
    if len(counts) < 2:
        counts = [0, 1]
    n = len(counts)
    max_c = max(1, max(counts))

    px0, px1 = 534.0, 886.0
    py_top, py_bot = 58.0, 174.0
    pts: list[tuple[float, float, int]] = []
    for i, c in enumerate(counts):
        px = px0 + (i / (n - 1)) * (px1 - px0)
        py = py_bot - (c / max_c) * (py_bot - py_top)
        pts.append((px, py, c))

    line_d = [f"M {pts[0][0]:.2f} {pts[0][1]:.2f}"]
    for i in range(1, len(pts)):
        x_prev, y_prev, _ = pts[i - 1]
        x_cur, y_cur, _ = pts[i]
        mx, my = (x_prev + x_cur) / 2.0, (y_prev + y_cur) / 2.0
        line_d.append(f"Q {x_prev:.2f} {y_prev:.2f} {mx:.2f} {my:.2f}")
    line_d.append(f"L {pts[-1][0]:.2f} {pts[-1][1]:.2f}")
    curve_path = " ".join(line_d)

    # Mark top 2 spaced peaks
    ranked = sorted(range(n), key=lambda idx: counts[idx], reverse=True)
    peaks: list[int] = []
    for idx in ranked:
        if counts[idx] <= 0:
            continue
        if all(abs(idx - prev) >= 8 for prev in peaks):
            peaks.append(idx)
        if len(peaks) == 2:
            break

    peak_marks = []
    for idx in peaks:
        px, py, val = pts[idx]
        cls = ' class="peak-star"' if dark else ""
        peak_marks.append(
            f'<path{cls} d="{star4_path(px, py, 4.8, 0.95, 1.38)}" fill="{p["accent_bright"] if dark else p["accent"]}"/>'
            f'<text x="{px:.1f}" y="{py - 9:.1f}" text-anchor="middle" class="mono" font-size="8.5" fill="{p["muted"]}">{val}</text>'
        )

    anim_css = ""
    if dark:
        anim_css = (
            "@keyframes bridgeGlide { 0%, 100% { transform: translateX(0px); opacity: 0.3; } 50% { transform: translateX(68px); opacity: 1.0; } }\n"
            "@keyframes peakBeat { 0%, 100% { opacity: 0.55; transform: scale(0.9); } 50% { opacity: 1.0; transform: scale(1.12); } }\n"
            ".bridge-dot { animation: bridgeGlide 5.7s ease-in-out infinite; }\n"
            ".peak-star { animation: peakBeat 4.1s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }\n"
        )

    summary = f"{total_90d} commits (90d) · {public_repos} repos · peak {peak_hour:02d}:00 {tz_label}"

    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="GitHub Activity">',
            f"<style>.mono {{ font-family: {MONO_FONT}; }}\n{anim_css}</style>",
            temples,
            bridge,
            bridge_dot,
            # Left Lens
            f'<circle cx="{lcx}" cy="{cy}" r="{r}" fill="none" stroke="{p["ink"]}" stroke-width="1.35" opacity="0.6"/>',
            "".join(spokes),
            mini_moon,
            hour_labels,
            f'<text x="{lcx}" y="226" text-anchor="middle" class="mono" font-size="9.5" letter-spacing="0.8" fill="{p["muted"]}">24h rhythm ({esc(tz_label)})</text>',
            # Right Lens
            f'<circle cx="{rcx}" cy="{cy}" r="{r}" fill="none" stroke="{p["ink"]}" stroke-width="1.35" opacity="0.6"/>',
            f'<circle cx="{rcx}" cy="{cy}" r="{gauge_r}" fill="none" stroke="{p["hairline"]}" stroke-width="3.2"/>',
            f'<circle cx="{rcx}" cy="{cy}" r="{gauge_r}" fill="none" stroke="{p["accent"]}" stroke-width="3.2" stroke-dasharray="{arc_len:.2f} {circ:.2f}" stroke-linecap="round" transform="rotate(-90 {rcx} {cy})"/>',
            pct_svg,
            f'<text x="{rcx}" y="{cy + 24}" text-anchor="middle" class="mono" font-size="9" letter-spacing="1.0" fill="{p["muted"]}">nocturnal</text>',
            f'<text x="{rcx}" y="226" text-anchor="middle" class="mono" font-size="9.5" letter-spacing="0.8" fill="{p["muted"]}">20:00 – 05:00</text>',
            # Right Panel: Lightcurve
            f'<line x1="{px0}" y1="{py_bot}" x2="{px1}" y2="{py_bot}" stroke="{p["hairline"]}" stroke-width="0.9"/>',
            f'<path d="{curve_path}" fill="none" stroke="{p["ink"] if not dark else p["accent"]}" stroke-width="1.5" stroke-linejoin="round"/>',
            "".join(peak_marks),
            f'<text x="{px0}" y="192" class="mono" font-size="8.5" fill="{p["muted"]}">-56d</text>',
            f'<text x="{px1}" y="192" text-anchor="end" class="mono" font-size="8.5" fill="{p["muted"]}">today</text>',
            f'<text x="{(px0 + px1) / 2:.1f}" y="226" text-anchor="middle" class="mono" font-size="9.5" letter-spacing="0.5" fill="{p["muted"]}">{esc(summary)}</text>',
            "</svg>",
        ]
    )


def generate_activity(activity: dict, assets_dir: Path) -> None:
    (assets_dir / "activity-dark.svg").write_text(render_activity(activity, dark=True), encoding="utf-8")
    (assets_dir / "activity-light.svg").write_text(render_activity(activity, dark=False), encoding="utf-8")
