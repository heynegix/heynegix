"""Pure-Python astronomical lunar phase calculator and SVG phase disc renderer."""

from __future__ import annotations

import math
from datetime import datetime, timezone

# Reference New Moon: 2000-01-06 18:14:00 UTC (Meeus / NASA standard epoch)
_REF_NEW_MOON = datetime(2000, 1, 6, 18, 14, 0, tzinfo=timezone.utc)
SYNODIC_MONTH = 29.530588853


def compute_moon_phase(dt_utc: datetime | None = None) -> dict[str, object]:
    """Compute lunar age, illumination percentage, phase name, and phase fraction (0..1)."""
    if dt_utc is None:
        dt_utc = datetime.now(timezone.utc)
    elif dt_utc.tzinfo is None:
        dt_utc = dt_utc.replace(tzinfo=timezone.utc)
    else:
        dt_utc = dt_utc.astimezone(timezone.utc)

    days_since = (dt_utc - _REF_NEW_MOON).total_seconds() / 86400.0
    age_days = days_since % SYNODIC_MONTH
    phase_fraction = age_days / SYNODIC_MONTH  # 0.0=New, 0.25=1st Q, 0.5=Full, 0.75=Last Q
    illumination_pct = (1.0 - math.cos(2.0 * math.pi * phase_fraction)) * 50.0

    # 8 standard lunar phases centered on octants
    idx = int(((phase_fraction * 8.0) + 0.5) % 8)
    names = [
        "New Moon",
        "Waxing Crescent",
        "First Quarter",
        "Waxing Gibbous",
        "Full Moon",
        "Waning Gibbous",
        "Last Quarter",
        "Waning Crescent",
    ]

    return {
        "date_utc": dt_utc.strftime("%Y-%m-%d"),
        "age_days": round(age_days, 1),
        "phase_fraction": phase_fraction,
        "illumination_pct": round(illumination_pct, 1),
        "phase_name": names[idx],
    }


def moon_disc_svg(
    cx: float,
    cy: float,
    r: float,
    phase_fraction: float,
    lit_color: str,
    shadow_color: str,
    stroke_color: str,
) -> str:
    """Render an astronomically accurate lunar disc SVG group at (cx, cy) with radius r."""
    p = phase_fraction % 1.0
    parts = [
        f'<g>',
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{shadow_color}" stroke="{stroke_color}" stroke-width="1.1"/>',
    ]

    # Near New Moon -> shadow only; near Full Moon -> full lit disc
    if p < 0.018 or p > 0.982:
        parts.append("</g>")
        return "".join(parts)

    if abs(p - 0.5) < 0.018:
        parts.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r - 0.5:.2f}" fill="{lit_color}"/>')
        parts.append("</g>")
        return "".join(parts)

    # Terminator x-radius: r * |cos(2*pi*p)|
    cos_p = math.cos(2.0 * math.pi * p)
    rx = max(0.25, abs(cos_p) * r)
    top_y = cy - r
    bot_y = cy + r

    if p < 0.5:
        # Waxing: right limb is lit (top -> bottom clockwise: sweep=1)
        outer = f"M {cx:.2f} {top_y:.2f} A {r:.2f} {r:.2f} 0 0 1 {cx:.2f} {bot_y:.2f}"
        # Return bottom -> top along terminator
        # Crescent (p < 0.25, cos_p > 0): curve bulges right (sweep=0)
        # Gibbous (p > 0.25, cos_p < 0): curve bulges left (sweep=1)
        term_sweep = 0 if cos_p >= 0 else 1
        term = f"A {rx:.2f} {r:.2f} 0 0 {term_sweep} {cx:.2f} {top_y:.2f} Z"
    else:
        # Waning: left limb is lit (top -> bottom counter-clockwise: sweep=0)
        outer = f"M {cx:.2f} {top_y:.2f} A {r:.2f} {r:.2f} 0 0 0 {cx:.2f} {bot_y:.2f}"
        # Gibbous (p < 0.75, cos_p < 0): terminator bulges right (sweep=0)
        # Crescent (p > 0.75, cos_p > 0): terminator bulges left (sweep=1)
        term_sweep = 0 if cos_p < 0 else 1
        term = f"A {rx:.2f} {r:.2f} 0 0 {term_sweep} {cx:.2f} {top_y:.2f} Z"

    parts.append(f'<path d="{outer} {term}" fill="{lit_color}"/>')
    parts.append(
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="none" stroke="{stroke_color}" stroke-width="1.1"/>'
    )
    parts.append("</g>")
    return "".join(parts)
