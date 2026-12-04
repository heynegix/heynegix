"""Fetch GitHub contribution & nocturnal commit activity with graceful preview fallback."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path


def load_activity_cache(cache_path: Path) -> dict:
    with cache_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _github_graphql(query: str, variables: dict, token: str) -> dict:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "nocturnal-ocular-readme",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    if "errors" in body:
        raise RuntimeError(f"GraphQL error: {body['errors']}")
    return body["data"]


def _github_rest(url: str, token: str) -> list | dict:
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "nocturnal-ocular-readme",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def refresh_activity(
    username: str,
    tz_offset_hours: int,
    tz_label: str,
    cache_path: Path,
) -> dict:
    """Refresh activity_cache.json from GitHub if live credentials are available; else return cache."""
    cached = load_activity_cache(cache_path)
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not username or username.startswith("YOUR_") or not token:
        return cached

    try:
        now_utc = datetime.now(timezone.utc)
        from_utc = now_utc - timedelta(days=90)
        gql = """
        query($login: String!, $from: DateTime!, $to: DateTime!) {
          user(login: $login) {
            repositories(privacy: PUBLIC, isFork: false) {
              totalCount
            }
            contributionsCollection(from: $from, to: $to) {
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays {
                    date
                    contributionCount
                  }
                }
              }
            }
          }
        }
        """
        data = _github_graphql(
            gql,
            {
                "login": username,
                "from": from_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "to": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
            token,
        )
        user = data.get("user")
        if not user:
            return cached

        public_repos = user["repositories"]["totalCount"]
        cal = user["contributionsCollection"]["contributionCalendar"]
        total_90d = cal["totalContributions"]

        days = []
        for w in cal["weeks"]:
            for d in w["contributionDays"]:
                days.append(d["contributionCount"])
        daily_56d = days[-56:] if len(days) >= 56 else ([0] * (56 - len(days)) + days)

        # Fetch recent public push events (up to 3 pages) for local-hour commit distribution
        hourly = [0] * 24
        tz = timezone(timedelta(hours=tz_offset_hours))
        for page in (1, 2, 3):
            events = _github_rest(
                f"https://api.github.com/users/{username}/events/public?per_page=100&page={page}",
                token,
            )
            if not isinstance(events, list) or not events:
                break
            for ev in events:
                if ev.get("type") != "PushEvent":
                    continue
                created = ev.get("created_at")
                if not created:
                    continue
                dt = datetime.fromisoformat(created.replace("Z", "+00:00")).astimezone(tz)
                commits = len(ev.get("payload", {}).get("commits", [])) or 1
                hourly[dt.hour] += commits

        total_h = sum(hourly)
        if total_h == 0:
            hourly = cached.get("hourly_counts", [1] * 24)
            total_h = sum(hourly)

        nocturnal_hours = {20, 21, 22, 23, 0, 1, 2, 3, 4, 5}
        nocturnal_sum = sum(hourly[h] for h in nocturnal_hours)
        nocturnal_pct = int(round((nocturnal_sum / max(1, total_h)) * 100))
        peak_hour = max(range(24), key=lambda h: hourly[h])

        updated = {
            "source": "github_live",
            "updated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "timezone_label": tz_label,
            "total_commits_90d": total_90d,
            "public_repos": public_repos,
            "nocturnal_pct": nocturnal_pct,
            "peak_hour": peak_hour,
            "hourly_counts": hourly,
            "daily_counts_56d": daily_56d,
        }
        with cache_path.open("w", encoding="utf-8") as f:
            json.dump(updated, f, indent=2)
        return updated
    except (urllib.error.URLError, RuntimeError, KeyError, ValueError):
        return cached
