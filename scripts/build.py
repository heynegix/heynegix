"""Main build orchestrator: generates v3 polyglot portraits, transparent Dual-World SVGs, README.md, and preview.html."""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from astronomy import compute_moon_phase
from github_activity import load_activity_cache, refresh_activity
from render_activity import generate_activity
from render_canvas import generate_canvas
from render_headings import generate_headings
from render_hero import generate_hero_title
from render_lunar import generate_lunar
from render_portrait import generate_portrait
from render_pulse import generate_pulse
from render_signal import generate_signal
from render_stack import generate_stack
from render_works import generate_works


def _picture(dark_src: str, light_src: str, width: str, alt: str) -> str:
    alt_esc = html.escape(alt, quote=True)
    return (
        "<picture>\n"
        f'<source media="(prefers-color-scheme: dark)" srcset="{dark_src}">\n'
        f'<img src="{light_src}" width="{width}" alt="{alt_esc}">\n'
        "</picture>"
    )


def _format_work_block(w: dict, idx: int, username: str) -> str:
    name = str(w.get("name", f"Project {idx}"))
    repo_url = html.escape(str(w.get("repo_url", f"https://github.com/{username}")), quote=True)
    demo_url = str(w.get("demo_url", "")).strip()
    l1 = html.escape(str(w.get("summary_line1", "")))
    l2 = html.escape(str(w.get("summary_line2", "")))
    tech = " · ".join(html.escape(str(t)) for t in w.get("tech", []))

    links = [f'<a href="{repo_url}">Repository</a>']
    if demo_url:
        links.append(f'<a href="{html.escape(demo_url, quote=True)}">Website</a>')

    wordmark = _picture(
        f"assets/type/work-{idx}-dark.svg",
        f"assets/type/work-{idx}-light.svg",
        "440",
        name,
    )
    meta_parts = [p for p in [tech, *links] if p]
    return (
        "<p>\n"
        f'<a href="{repo_url}">\n{wordmark}\n</a>\n'
        "<br>\n"
        f"{l1}<br>\n"
        f"{l2}<br>\n"
        f'<sub>{" · ".join(meta_parts)}</sub>\n'
        "</p>"
    )


def render_readme(profile: dict, canvas: dict, moon: dict) -> str:
    username = str(profile.get("github_username", "YOUR_USERNAME"))
    display_name = str(profile.get("display_name", "YOUR_NAME"))
    handle = str(profile.get("handle_label", f"@{username}"))
    meta = str(profile.get("meta_line", ""))
    tagline = str(profile.get("tagline", ""))
    works = profile.get("works", [])[:2]
    x_handle = str(profile.get("x_handle", "YOUR_X_HANDLE")).lstrip("@")
    worker_url = str(profile.get("pulse_worker_url", "")).strip().rstrip("/")

    portrait_pic = _picture(
        "assets/portrait-dark.png",
        "assets/portrait-light.png",
        "220",
        f"{display_name} portrait (executable Python polyglot)",
    )
    title_pic = _picture(
        "assets/hero-title-dark.svg",
        "assets/hero-title-light.svg",
        "100%",
        display_name,
    )
    polyglot_cmd = f"curl -sLo p.png https://raw.githubusercontent.com/{username}/{username}/main/assets/portrait-dark.png && python3 p.png"

    h_pulse = _picture("assets/type/pulse-dark.svg", "assets/type/pulse-light.svg", "100%", "Vital Signs")
    pulse_dark_src = f"{worker_url}/pulse-dark.svg" if worker_url else "assets/pulse-dark.svg"
    pulse_light_src = f"{worker_url}/pulse-light.svg" if worker_url else "assets/pulse-light.svg"
    pulse_pic = _picture(pulse_dark_src, pulse_light_src, "100%", "Live PC vital signs and typing EKG")

    h_work = _picture("assets/type/work-dark.svg", "assets/type/work-light.svg", "100%", "Selected Work")
    work_blocks = "\n\n".join(_format_work_block(w, idx, username) for idx, w in enumerate(works, start=1))

    h_stack = _picture("assets/type/stack-dark.svg", "assets/type/stack-light.svg", "100%", "Stack")
    stack_pic = _picture("assets/stack-dark.svg", "assets/stack-light.svg", "100%", "Python, Java, Rust")

    h_act = _picture("assets/type/activity-dark.svg", "assets/type/activity-light.svg", "100%", "Activity")
    act_pic = _picture("assets/activity-dark.svg", "assets/activity-light.svg", "100%", "24h commit dial and 56-day lightcurve")

    h_canvas = _picture("assets/type/canvas-dark.svg", "assets/type/canvas-light.svg", "100%", "Shared Canvas")
    canvas_pic = _picture("assets/canvas-dark.svg", "assets/canvas-light.svg", "100%", "16x10 shared monochrome pixel canvas")
    strokes_count = int(canvas.get("total_strokes", 0))
    issue_base = (
        f"https://github.com/{html.escape(username, quote=True)}/{html.escape(username, quote=True)}"
        "/issues/new?template=paint-pixel.yml&amp;labels=pixel"
    )
    paint_links = " · ".join(
        [
            f'<a href="{issue_base}&amp;color=ink&amp;title=pixel%3A+">■ Ink</a>',
            f'<a href="{issue_base}&amp;color=silver&amp;title=pixel%3A+">■ Silver</a>',
            f'<a href="{issue_base}&amp;color=moonlight&amp;title=pixel%3A+">✦ Moonlight</a>',
            f'<a href="{issue_base}&amp;color=erase&amp;title=pixel%3A+">□ Erase</a>',
        ]
    )

    h_find = _picture("assets/type/find-me-dark.svg", "assets/type/find-me-light.svg", "100%", "Find Me")
    x_url = f"https://x.com/{html.escape(x_handle, quote=True)}"
    x_pic = _picture("assets/x-dark.svg", "assets/x-light.svg", "48", f"X @{x_handle}")

    moon_pic = _picture("assets/moon-dark.svg", "assets/moon-light.svg", "32", str(moon["phase_name"]))
    moon_line = (
        f'<!--moon-phase-->{moon["phase_name"]} · {moon["illumination_pct"]:.0f}% illuminated · '
        f'{moon["date_utc"]} UTC<!--/moon-phase-->'
    )

    return (
        "<div align=\"center\">\n\n"
        f"{portrait_pic}\n\n"
        f"{title_pic}\n\n"
        "<p>\n"
        f"{html.escape(tagline)}\n"
        "</p>\n"
        "<p>\n"
        f"<code>{html.escape(handle)}</code> · {html.escape(meta)}\n"
        "</p>\n"
        "<p>\n"
        "<sub>Psst: the portrait above is also a runnable Python program.</sub><br>\n"
        f"<sub><code>{html.escape(polyglot_cmd)}</code></sub>\n"
        "</p>\n\n"
        "<br>\n\n"
        f"{h_pulse}\n\n"
        f"{pulse_pic}\n\n"
        "<br>\n\n"
        f"{h_work}\n\n"
        f"{work_blocks}\n\n"
        "<br>\n\n"
        f"{h_stack}\n\n"
        f"{stack_pic}\n\n"
        "<br>\n\n"
        f"{h_act}\n\n"
        f"{act_pic}\n\n"
        "<br>\n\n"
        f"{h_canvas}\n\n"
        f"{canvas_pic}\n\n"
        "<p>\n"
        f"Paint: {paint_links} · <sub><!--stroke-count-->{strokes_count}<!--/stroke-count--> strokes</sub>\n"
        "</p>\n"
        "<details>\n"
        "<summary><sub>Watch canvas timelapse</sub></summary>\n"
        "<p>\n"
        '<img src="assets/canvas-timelapse.gif" width="320" alt="Shared canvas timelapse">\n'
        "</p>\n"
        "</details>\n\n"
        "<br>\n\n"
        f"{h_find}\n\n"
        "<p>\n"
        f'<a href="{x_url}">\n{x_pic}\n</a>\n'
        "<br>\n"
        f'<a href="{x_url}">@{html.escape(x_handle)}</a>\n'
        "</p>\n\n"
        "<br>\n\n"
        "<p>\n"
        f"{moon_pic}\n"
        "<br>\n"
        f"<sub>{moon_line}</sub><br>\n"
        "<sub>Shh... quietly crafted for dark and light modes.</sub>\n"
        "</p>\n\n"
        "</div>\n"
    )


def render_preview_html(profile: dict, canvas: dict, moon: dict) -> str:
    display_name = html.escape(str(profile.get("display_name", "YOUR_NAME")))
    username = str(profile.get("github_username", "YOUR_USERNAME"))
    handle = html.escape(str(profile.get("handle_label", f"@{username}")))
    meta = html.escape(str(profile.get("meta_line", "")))
    tagline = html.escape(str(profile.get("tagline", "")))
    works = profile.get("works", [])[:2]
    x_handle = html.escape(str(profile.get("x_handle", "YOUR_X_HANDLE")).lstrip("@"))
    strokes_count = int(canvas.get("total_strokes", 0))
    polyglot_cmd = html.escape(
        f"curl -sLo p.png https://raw.githubusercontent.com/{username}/{username}/main/assets/portrait-dark.png && python3 p.png"
    )

    works_html = []
    for idx, w in enumerate(works, start=1):
        name = html.escape(str(w.get("name", f"Project {idx}")))
        repo_url = html.escape(str(w.get("repo_url", "#")), quote=True)
        demo_url = str(w.get("demo_url", "")).strip()
        l1 = html.escape(str(w.get("summary_line1", "")))
        l2 = html.escape(str(w.get("summary_line2", "")))
        tech = " · ".join(html.escape(str(t)) for t in w.get("tech", []))
        links = [f'<a href="{repo_url}">Repository</a>']
        if demo_url:
            links.append(f'<a href="{html.escape(demo_url, quote=True)}">Website</a>')
        sub_line = " · ".join([p for p in [tech, *links] if p])
        works_html.append(
            f'<p class="work-item">'
            f'<a href="{repo_url}"><img class="work-title" data-swap="assets/type/work-{idx}-{{mode}}.svg" src="assets/type/work-{idx}-dark.svg" alt="{name}" /></a>'
            f'<br>{l1}<br>{l2}<br><sub>{sub_line}</sub></p>'
        )

    issue_base = f"https://github.com/{html.escape(username)}/{html.escape(username)}/issues/new?template=paint-pixel.yml&labels=pixel"
    moon_line = f'{moon["phase_name"]} · {moon["illumination_pct"]:.0f}% illuminated · {moon["date_utc"]} UTC'

    return f"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{display_name} — GitHub Profile README Preview</title>
  <style>
    :root {{
      --canvas: #0d1117;
      --fg: #e6edf3;
      --muted: #8d96a0;
      --link: #4493f8;
      --code-bg: rgba(110, 118, 129, 0.4);
      --border: #30363d;
      --bar-bg: rgba(22, 27, 34, 0.9);
    }}
    html[data-theme="light"] {{
      --canvas: #ffffff;
      --fg: #1f2328;
      --muted: #656d76;
      --link: #0969da;
      --code-bg: rgba(175, 184, 193, 0.2);
      --border: #d0d7de;
      --bar-bg: rgba(246, 248, 250, 0.92);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 40px 20px 64px;
      background: var(--canvas);
      color: var(--fg);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
      font-size: 16px;
      line-height: 1.5;
      transition: background 0.25s ease, color 0.25s ease;
    }}
    .theme-btn {{
      position: fixed;
      top: 14px;
      right: 16px;
      z-index: 20;
      cursor: pointer;
      padding: 6px 12px;
      border-radius: 6px;
      border: 1px solid var(--border);
      background: var(--bar-bg);
      color: var(--fg);
      font-size: 12px;
      font-weight: 500;
    }}
    .markdown-body {{
      max-width: 896px;
      margin: 0 auto;
      text-align: center;
    }}
    p {{ margin: 0 0 16px; }}
    a {{ color: var(--link); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    code {{
      padding: 0.2em 0.4em;
      font-size: 85%;
      background: var(--code-bg);
      border-radius: 6px;
      font-family: ui-monospace, SFMono-Regular, SF Mono, Menlo, Consolas, monospace;
    }}
    sub {{ font-size: 75%; color: var(--muted); vertical-align: baseline; }}
    summary {{ cursor: pointer; color: var(--muted); list-style-position: inside; }}
    img {{ max-width: 100%; height: auto; display: inline-block; }}
    .full {{ width: 100%; display: block; }}
    .portrait {{ width: 220px; height: 220px; }}
    .work-title {{ width: 440px; max-width: 100%; }}
    .work-item {{ margin: 18px 0 26px; }}
    .spacer {{ height: 18px; }}
  </style>
</head>
<body>
  <button id="toggleBtn" class="theme-btn" type="button">Theme: Dark</button>
  <article class="markdown-body">
    <p><img class="portrait" data-swap="assets/portrait-{{mode}}.png" src="assets/portrait-dark.png" alt="Portrait" /></p>
    <p><img class="full" data-swap="assets/hero-title-{{mode}}.svg" src="assets/hero-title-dark.svg" alt="{display_name}" /></p>
    <p>{tagline}</p>
    <p><code>{handle}</code> · {meta}</p>
    <p><sub>Psst: the portrait above is also a runnable Python program.</sub><br><sub><code>{polyglot_cmd}</code></sub></p>
    <div class="spacer"></div>
    <p><img class="full" data-swap="assets/type/pulse-{{mode}}.svg" src="assets/type/pulse-dark.svg" alt="Vital Signs" /></p>
    <p><img class="full" data-swap="assets/pulse-{{mode}}.svg" src="assets/pulse-dark.svg" alt="Vital EKG" /></p>
    <div class="spacer"></div>
    <p><img class="full" data-swap="assets/type/work-{{mode}}.svg" src="assets/type/work-dark.svg" alt="Selected Work" /></p>
    {"".join(works_html)}
    <div class="spacer"></div>
    <p><img class="full" data-swap="assets/type/stack-{{mode}}.svg" src="assets/type/stack-dark.svg" alt="Stack" /></p>
    <p><img class="full" data-swap="assets/stack-{{mode}}.svg" src="assets/stack-dark.svg" alt="Stack Orrery" /></p>
    <div class="spacer"></div>
    <p><img class="full" data-swap="assets/type/activity-{{mode}}.svg" src="assets/type/activity-dark.svg" alt="Activity" /></p>
    <p><img class="full" data-swap="assets/activity-{{mode}}.svg" src="assets/activity-dark.svg" alt="Activity Telemetry" /></p>
    <div class="spacer"></div>
    <p><img class="full" data-swap="assets/type/canvas-{{mode}}.svg" src="assets/type/canvas-dark.svg" alt="Shared Canvas" /></p>
    <p><img class="full" data-swap="assets/canvas-{{mode}}.svg" src="assets/canvas-dark.svg" alt="16x10 Shared Canvas" /></p>
    <p>
      Paint:
      <a href="{issue_base}&color=ink&title=pixel%3A+">■ Ink</a> ·
      <a href="{issue_base}&color=silver&title=pixel%3A+">■ Silver</a> ·
      <a href="{issue_base}&color=moonlight&title=pixel%3A+">✦ Moonlight</a> ·
      <a href="{issue_base}&color=erase&title=pixel%3A+">□ Erase</a> ·
      <sub>{strokes_count} strokes</sub>
    </p>
    <details>
      <summary><sub>Watch canvas timelapse</sub></summary>
      <p><img src="assets/canvas-timelapse.gif" width="320" alt="Canvas timelapse" /></p>
    </details>
    <div class="spacer"></div>
    <p><img class="full" data-swap="assets/type/find-me-{{mode}}.svg" src="assets/type/find-me-dark.svg" alt="Find Me" /></p>
    <p>
      <a href="https://x.com/{x_handle}"><img width="48" data-swap="assets/x-{{mode}}.svg" src="assets/x-dark.svg" alt="X" /></a>
      <br><a href="https://x.com/{x_handle}">@{x_handle}</a>
    </p>
    <div class="spacer"></div>
    <p>
      <img width="32" data-swap="assets/moon-{{mode}}.svg" src="assets/moon-dark.svg" alt="Moon Phase" />
      <br><sub>{moon_line}</sub><br>
      <sub>Shh... quietly crafted for dark and light modes.</sub>
    </p>
  </article>
  <script>
    const btn = document.getElementById("toggleBtn");
    const root = document.documentElement;
    function applyTheme(mode) {{
      root.setAttribute("data-theme", mode);
      document.querySelectorAll("img[data-swap]").forEach((img) => {{
        img.src = img.getAttribute("data-swap").replace("{{mode}}", mode);
      }});
      btn.textContent = mode === "dark" ? "Theme: Dark" : "Theme: Light";
    }}
    const q = new URLSearchParams(window.location.search).get("theme");
    if (q === "light" || q === "dark") applyTheme(q);
    btn.addEventListener("click", () => {{
      applyTheme(root.getAttribute("data-theme") === "dark" ? "light" : "dark");
    }});
  </script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Living Midnight Artifact GitHub Profile README assets.")
    parser.add_argument("--refresh-activity", action="store_true", help="Query GitHub API when GITHUB_TOKEN is set.")
    parser.add_argument("--canvas-only", action="store_true", help="Only regenerate Shared Canvas SVGs, GIF & README.")
    args = parser.parse_args()

    profile = json.loads((ROOT_DIR / "profile.json").read_text(encoding="utf-8"))
    canvas = json.loads((ROOT_DIR / "data" / "canvas.json").read_text(encoding="utf-8"))
    history = json.loads((ROOT_DIR / "data" / "canvas_history.json").read_text(encoding="utf-8"))
    vital = json.loads((ROOT_DIR / "data" / "vital.json").read_text(encoding="utf-8"))
    assets_dir = ROOT_DIR / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    moon = compute_moon_phase()

    if args.canvas_only:
        generate_canvas(canvas, history, assets_dir)
    else:
        cache_path = ROOT_DIR / "data" / "activity_cache.json"
        if args.refresh_activity:
            activity = refresh_activity(
                profile.get("github_username", ""),
                int(profile.get("timezone_offset_hours", 9)),
                str(profile.get("timezone_label", "JST")),
                cache_path,
            )
        else:
            activity = load_activity_cache(cache_path)

        generate_portrait(profile, assets_dir)
        generate_hero_title(profile, assets_dir)
        generate_pulse(vital, assets_dir)
        generate_headings(assets_dir / "type")
        generate_works(profile, assets_dir / "type")
        generate_stack(profile, assets_dir)
        generate_activity(activity, assets_dir)
        generate_canvas(canvas, history, assets_dir)
        generate_signal(profile, assets_dir)
        generate_lunar(assets_dir, moon=moon)

    (ROOT_DIR / "README.md").write_text(render_readme(profile, canvas, moon), encoding="utf-8")
    (ROOT_DIR / "preview.html").write_text(render_preview_html(profile, canvas, moon), encoding="utf-8")
    print("Built v3 Living Midnight Artifact README and assets successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
