"""Render transparent borderless Vital Signs EKG SVG (assets/pulse-{dark,light}.svg)."""

from __future__ import annotations

from pathlib import Path

from svg_theme import MONO_FONT, esc, get_palette

W, H = 920, 128


def _build_ekg_path(status: str, bpm_equiv: int) -> tuple[str, list[float]]:
    """Generate a clean P-Q-R-S-T electrocardiogram polyline across x=56..864 at baseline y=58."""
    y0 = 58.0
    x_start, x_end = 56.0, 864.0

    if status == "asleep":
        # Flatline with a single gentle breathing blip near center
        d = f"M {x_start:.1f} {y0:.1f} L 430 {y0:.1f} L 444 {y0 - 4:.1f} L 456 {y0 + 3:.1f} L 468 {y0:.1f} L {x_end:.1f} {y0:.1f}"
        return d, []

    if status == "idle":
        # Calm slow resting rhythm (4 beats)
        beats = 4
        amp = 0.65
    else:
        # Coding / active rhythm: 5 to 8 beats scaled by BPM
        beats = max(5, min(8, round(bpm_equiv / 16.0)))
        amp = 1.0

    span = x_end - x_start
    period = span / beats
    pts: list[str] = [f"M {x_start:.1f} {y0:.1f}"]
    r_peaks: list[float] = []

    for b in range(beats):
        bx = x_start + b * period
        mid = bx + period * 0.45
        # P wave
        pts.append(f"L {mid - 26:.1f} {y0:.1f}")
        pts.append(f"L {mid - 21:.1f} {y0 - 5.5 * amp:.1f}")
        pts.append(f"L {mid - 16:.1f} {y0:.1f}")
        # Q-R-S spike
        pts.append(f"L {mid - 9:.1f} {y0:.1f}")
        pts.append(f"L {mid - 5:.1f} {y0 + 7.0 * amp:.1f}")
        pts.append(f"L {mid:.1f} {y0 - 34.0 * amp:.1f}")
        r_peaks.append(mid)
        pts.append(f"L {mid + 5:.1f} {y0 + 13.0 * amp:.1f}")
        pts.append(f"L {mid + 9:.1f} {y0:.1f}")
        # T wave
        pts.append(f"L {mid + 16:.1f} {y0:.1f}")
        pts.append(f"L {mid + 22:.1f} {y0 - 8.5 * amp:.1f}")
        pts.append(f"L {mid + 29:.1f} {y0:.1f}")

    pts.append(f"L {x_end:.1f} {y0:.1f}")
    return " ".join(pts), r_peaks


def render_pulse(vital: dict, dark: bool) -> str:
    p = get_palette(dark)
    status = str(vital.get("status", "coding")).lower()
    lang = str(vital.get("lang", "")).strip()
    kpm = int(vital.get("kpm", 0))
    bpm = int(vital.get("bpm_equiv", 72))
    cpu = int(vital.get("cpu_pct", 0))
    local_time = str(vital.get("local_time", ""))

    ekg_path, r_peaks = _build_ekg_path(status, bpm)
    sweep_dur = max(1.8, min(5.5, 220.0 / max(40, bpm)))

    # Status label formatting
    if status == "asleep":
        status_text = f"asleep · no recent signal · {local_time}".strip(" ·")
    elif status == "idle":
        status_text = f"awake · idle · cpu {cpu}% · {local_time}".strip(" ·")
    else:
        lang_part = f"coding {lang}" if lang else "coding"
        kpm_part = f"{kpm} kpm" if kpm > 0 else f"{bpm} bpm"
        status_text = f"awake · {lang_part} · {kpm_part} · cpu {cpu}% · {local_time}".strip(" ·")

    # Light mode: fine archival paper polygraph vertical timing ticks
    ticks_svg = ""
    if not dark:
        ticks = []
        for tx in range(56, 865, 27):
            h_line = 22 if (tx - 56) % 108 == 0 else 10
            ticks.append(f'<line x1="{tx}" y1="{58 - h_line}" x2="{tx}" y2="{58 + h_line}"/>')
        ticks_svg = f'<g stroke="{p["hairline"]}" stroke-width="0.7" opacity="0.85">{"".join(ticks)}</g>'

    # Dark mode: base dim EKG + animated traveling Moonlight Silver-Blue highlight sweep
    if dark:
        trace_col = p["accent_dim"]
        highlight = (
            f'<path class="ekg-sweep" d="{ekg_path}" fill="none" stroke="{p["accent_bright"]}" '
            'stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="140 980"/>'
        )
        dot_cls = ' class="live-dot"' if status != "asleep" else ""
        dot_col = p["accent_bright"] if status != "asleep" else p["muted"]
        css = (
            f".mono {{ font-family: {MONO_FONT}; }}\n"
            "@keyframes ekgSweep { from { stroke-dashoffset: 1120; } to { stroke-dashoffset: 0; } }\n"
            "@keyframes dotBeat { 0%, 100% { opacity: 0.35; transform: scale(0.85); } 25% { opacity: 1.0; transform: scale(1.2); } }\n"
            f".ekg-sweep {{ animation: ekgSweep {sweep_dur:.2f}s linear infinite; }}\n"
            f".live-dot {{ animation: dotBeat {max(0.7, 60.0 / max(45, bpm)):.2f}s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }}\n"
        )
    else:
        trace_col = p["ink"]
        highlight = ""
        # Accent dots on R-peaks in Light Twilight Blue
        if r_peaks:
            highlight = "".join(
                f'<circle cx="{rx:.1f}" cy="{58.0 - (34.0 if status != "idle" else 22.1):.1f}" r="1.9" fill="{p["accent"]}"/>'
                for rx in r_peaks
            )
        dot_cls = ""
        dot_col = p["accent"] if status != "asleep" else p["muted"]
        css = f".mono {{ font-family: {MONO_FONT}; }}"

    # Live status dot + centered summary text
    summary_y = 112.0
    dot_x = 460.0 - len(status_text) * 3.15 - 12.0

    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Vital signs: {esc(status_text)}">',
            f"<style>{css}</style>",
            ticks_svg,
            f'<line x1="56" y1="58" x2="864" y2="58" stroke="{p["hairline"]}" stroke-width="0.7" opacity="0.65"/>',
            f'<path d="{ekg_path}" fill="none" stroke="{trace_col}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>',
            highlight,
            f'<circle{dot_cls} cx="{dot_x:.1f}" cy="{summary_y - 3.5:.1f}" r="3.0" fill="{dot_col}"/>',
            f'<text x="464" y="{summary_y:.1f}" text-anchor="middle" class="mono" font-size="10.5" letter-spacing="0.4" fill="{p["muted"]}">{esc(status_text)}</text>',
            "</svg>",
        ]
    )


def generate_pulse(vital: dict, assets_dir: Path) -> None:
    (assets_dir / "pulse-dark.svg").write_text(render_pulse(vital, dark=True), encoding="utf-8")
    (assets_dir / "pulse-light.svg").write_text(render_pulse(vital, dark=False), encoding="utf-8")
