"""Privacy-safe local PC heartbeat agent for the Vital Signs EKG Worker.

Only emits coarse status, language process hint, CPU %, local time, and optional raw typing cadence (kpm).
NEVER records window titles, file names, or keystroke characters.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

_KEY_LOCK = threading.Lock()
_KEY_TIMES: list[float] = []


def _default_worker_url() -> str:
    env_url = os.environ.get("VITAL_WORKER_URL", "").strip()
    if env_url:
        return env_url
    profile_path = Path(__file__).resolve().parent.parent / "profile.json"
    try:
        data = json.loads(profile_path.read_text(encoding="utf-8"))
        return str(data.get("pulse_worker_url", "")).strip()
    except Exception:
        return ""


def _start_cadence_listener() -> bool:
    """Optionally count raw keypress timestamps (never recording which keys) if pynput is installed."""
    try:
        from pynput import keyboard  # type: ignore

        def on_press(_key: object) -> None:
            now = time.time()
            with _KEY_LOCK:
                _KEY_TIMES.append(now)

        listener = keyboard.Listener(on_press=on_press)
        listener.daemon = True
        listener.start()
        return True
    except Exception:
        return False


def _current_kpm() -> int:
    cutoff = time.time() - 60.0
    with _KEY_LOCK:
        _KEY_TIMES[:] = [t for t in _KEY_TIMES if t >= cutoff]
        return len(_KEY_TIMES)


def _sample_cpu_pct() -> int:
    try:
        import psutil  # type: ignore

        return int(round(psutil.cpu_percent(interval=0.2)))
    except Exception:
        pass

    if os.name == "nt":
        try:
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average"],
                text=True,
                timeout=3,
            ).strip()
            return max(0, min(100, int(round(float(out)))))
        except Exception:
            return 0
    try:
        load1 = os.getloadavg()[0]
        cores = os.cpu_count() or 1
        return max(0, min(100, int(round((load1 / cores) * 100))))
    except Exception:
        return 0


def _detect_coarse_lang(override: str) -> str:
    if override:
        return override
    procs = ""
    try:
        if os.name == "nt":
            procs = subprocess.check_output(["tasklist", "/FO", "CSV", "/NH"], text=True, timeout=3).lower()
        else:
            procs = subprocess.check_output(["ps", "-eo", "comm"], text=True, timeout=3).lower()
    except Exception:
        return ""

    if "rust-analyzer" in procs or "cargo.exe" in procs or "\ncargo\n" in procs:
        return "Rust"
    if "python" in procs:
        return "Python"
    if "idea64" in procs or "java.exe" in procs or "jdtls" in procs:
        return "Java"
    if "code.exe" in procs or "nvim" in procs or "cursor" in procs:
        return "Code"
    return ""


def build_payload(lang_override: str, tz_offset: int, tz_label: str, track_cadence: bool) -> dict:
    tz = timezone(timedelta(hours=tz_offset))
    now = datetime.now(tz)
    cpu = _sample_cpu_pct()
    lang = _detect_coarse_lang(lang_override)
    kpm = _current_kpm() if track_cadence else 0

    if track_cadence:
        status = "coding" if kpm >= 12 else ("idle" if cpu < 12 else "coding")
    else:
        status = "coding" if (lang or cpu >= 15) else "idle"

    if status == "idle":
        bpm_equiv = 62
    elif kpm > 0:
        bpm_equiv = max(68, min(148, 68 + kpm // 2))
    else:
        bpm_equiv = max(70, min(124, 72 + cpu // 2))

    return {
        "status": status,
        "lang": lang,
        "kpm": kpm,
        "bpm_equiv": bpm_equiv,
        "cpu_pct": cpu,
        "local_time": f"{now.strftime('%H:%M')} {tz_label}",
    }


def post_beat(worker_url: str, token: str, payload: dict) -> None:
    url = worker_url.rstrip("/") + "/beat"
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "nocturnal-vital-agent/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        if resp.status >= 300:
            raise RuntimeError(f"HTTP {resp.status}")


def main() -> int:
    default_url = _default_worker_url()
    parser = argparse.ArgumentParser(description="Send privacy-safe PC heartbeat to Cloudflare Worker.")
    parser.add_argument("--url", default=default_url, help="Worker base URL (defaults to profile.json pulse_worker_url).")
    parser.add_argument("--token", default=os.environ.get("VITAL_BEAT_TOKEN", ""))
    parser.add_argument("--interval", type=int, default=60, help="Heartbeat interval in seconds.")
    parser.add_argument("--lang", default="", help="Override coarse language label (e.g. Rust, Python, Java).")
    parser.add_argument("--tz-offset", type=int, default=9)
    parser.add_argument("--tz-label", default="JST")
    parser.add_argument("--track-cadence", action="store_true", help="Count keystrokes/min (requires pynput; keys are never logged).")
    parser.add_argument("--once", action="store_true", help="Send one heartbeat and exit.")
    parser.add_argument("--dry-run", action="store_true", help="Sample once and print payload without sending.")
    args = parser.parse_args()

    cadence_active = _start_cadence_listener() if args.track_cadence else False
    if args.track_cadence and not cadence_active and not args.dry_run:
        print("Note: pynput not installed; running without keystroke cadence.", file=sys.stderr)

    if args.dry_run:
        payload = build_payload(args.lang, args.tz_offset, args.tz_label, cadence_active)
        print(json.dumps(payload, indent=2))
        return 0

    worker_url = (args.url or "").strip()
    if not worker_url or "your-worker.workers.dev" in worker_url:
        hint = f" (configured in profile.json: {default_url})" if default_url and "your-worker.workers.dev" not in default_url else ""
        print(
            f"Error: invalid or placeholder --url '{worker_url}'. Pass your deployed Worker URL{hint}, "
            "or omit --url to load pulse_worker_url from profile.json.",
            file=sys.stderr,
        )
        return 2

    token = (args.token or "").strip()
    if not token or token == "YOUR_BEAT_TOKEN":
        print(
            "Error: missing or placeholder --token. Pass the secret value you configured with "
            "`npx wrangler secret put BEAT_TOKEN` (or set VITAL_BEAT_TOKEN).",
            file=sys.stderr,
        )
        return 2

    while True:
        payload = build_payload(args.lang, args.tz_offset, args.tz_label, cadence_active)
        try:
            post_beat(worker_url, token, payload)
            print(f"[{payload['local_time']}] beat sent: {payload}")
        except Exception as exc:
            print(f"Warning: failed to send beat: {exc}", file=sys.stderr)
        if args.once:
            break
        time.sleep(max(15, args.interval))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
