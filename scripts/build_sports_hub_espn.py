"""Build the Sports Data Hub page (docs/sports-data/index.html) from ESPN feeds.

Reads the NBA and MLB files that publish_multisport_espn.py already writes:

- docs/sports-data/data/nba_schedule.json, mlb_schedule.json
- docs/sports-data/data/nba_standings_espn.json, mlb_standings_espn.json

and renders the same page layout the API-Sports publisher used, keeping the
#basketball and #baseball anchors so existing links still work. No network
access or API key is needed.

Run: python scripts/build_sports_hub_espn.py
"""

from __future__ import annotations

import html
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("SPORTS_HUB_DATA_DIR", ROOT / "docs" / "sports-data" / "data"))
PAGE_PATH = Path(os.environ.get("SPORTS_HUB_PAGE", DATA_DIR.parent / "index.html"))

# anchor id -> ESPN feed key and display label
SECTIONS = [
    {"anchor": "basketball", "key": "nba", "label": "NBA Basketball"},
    {"anchor": "baseball", "key": "mlb", "label": "MLB Baseball"},
]

RECENT_LIMIT = 15
UPCOMING_LIMIT = 25

GAME_FIELDS = [
    ("date_utc", "UTC date"),
    ("status", "Status"),
    ("away_team", "Away"),
    ("away_score", "Score"),
    ("home_team", "Home"),
    ("home_score", "Score"),
]
STANDINGS_FIELDS = [
    ("position", "Pos"),
    ("group", "Group"),
    ("team", "Team"),
    ("played", "Played"),
    ("wins", "Wins"),
    ("losses", "Losses"),
    ("percentage", "Win %"),
]


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    return data if isinstance(data, dict) else {}


def parse_utc(value: Any) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def is_finished(game: dict[str, Any]) -> bool:
    return str(game.get("status_code", "")).upper() in {"FT", "AET", "PEN", "FINAL"} or str(
        game.get("status", "")
    ).lower().startswith("final")


def select_games(events: list[dict[str, Any]], now: datetime) -> list[dict[str, Any]]:
    """Most recent finished games first, then upcoming games in date order."""
    dated = [(parse_utc(g.get("date_utc")), g) for g in events if isinstance(g, dict)]
    dated = [(d, g) for d, g in dated if d is not None]
    recent = sorted(
        [(d, g) for d, g in dated if is_finished(g) or d <= now], key=lambda item: item[0], reverse=True
    )[:RECENT_LIMIT]
    upcoming = sorted([(d, g) for d, g in dated if not is_finished(g) and d > now], key=lambda item: item[0])[
        :UPCOMING_LIMIT
    ]
    return [g for _, g in recent] + [g for _, g in upcoming]


def format_percentage(value: Any) -> str:
    try:
        return f"{float(value):.3f}"
    except (TypeError, ValueError):
        return str(value or "")


def sort_standings(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def key(row: dict[str, Any]) -> tuple[str, int]:
        try:
            position = int(row.get("position") or 0)
        except (TypeError, ValueError):
            position = 0
        return (str(row.get("group", "")), position)

    cleaned = [dict(row, percentage=format_percentage(row.get("percentage"))) for row in rows if isinstance(row, dict)]
    return sorted(cleaned, key=key)


def table_html(rows: list[dict[str, Any]], fields: list[tuple[str, str]], empty: str) -> str:
    if not rows:
        return f'<p class="empty">{html.escape(empty)}</p>'
    head = "".join(f"<th>{html.escape(label)}</th>" for _, label in fields)
    body = []
    for row in rows:
        cells = "".join(f"<td>{html.escape(str(row.get(key, '') if row.get(key) is not None else ''))}</td>" for key, _ in fields)
        body.append(f"<tr>{cells}</tr>")
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def section_html(section: dict[str, str], schedule: dict[str, Any], standings: dict[str, Any], now: datetime) -> str:
    key = section["key"]
    events = schedule.get("events") or []
    games = select_games(events, now)
    standing_rows = sort_standings(standings.get("standings") or [])
    season = next((str(g.get("season")) for g in events if isinstance(g, dict) and g.get("season")), "")
    window = str(schedule.get("dates_requested", ""))
    season_metric = f"<span><b>{html.escape(season)}</b> season</span>" if season else ""
    empty_games = (
        f"No games in the current window ({window}). The league may be in its offseason."
        if window
        else "No games published yet."
    )
    return f"""
<section id="{section['anchor']}" class="panel">
  <div class="panel-head"><div><span class="kicker">{html.escape(section['anchor'])}</span><h2>{html.escape(section['label'])}</h2></div>
  <div class="metrics"><span><b>{len(events)}</b> games in window</span><span><b>{len(standing_rows)}</b> standings rows</span>{season_metric}</div></div>
  <p>Source: ESPN public scoreboard and standings feeds. Schedule window: <b>{html.escape(window or 'n/a')}</b>.</p>
  <div class="downloads"><a href="data/{key}_schedule.json">Schedule JSON</a><a href="data/{key}_standings_espn.json">Standings JSON</a></div>
  <h3>Recent and upcoming games</h3>
  {table_html(games, GAME_FIELDS, empty_games)}
  <h3>Standings</h3>
  {table_html(standing_rows, STANDINGS_FIELDS, "No standings published yet.")}
</section>
"""


STYLE = (
    ":root{--ink:#102a43;--muted:#627d98;--line:#d9e2ec;--bg:#f5f7fa;--card:#fff;--accent:#0b7285}*{box-sizing:border-box}"
    "body{margin:0;font-family:system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--ink)}"
    "header{background:var(--ink);color:#fff;padding:36px 20px}header div,main{max-width:1180px;margin:auto}"
    "header h1{margin:0 0 8px;font-size:clamp(2rem,5vw,3.5rem)}header p{margin:0;color:#d9e2ec}"
    "nav{margin-top:18px;display:flex;gap:10px;flex-wrap:wrap}nav a,.downloads a{display:inline-block;padding:8px 12px;border-radius:999px;text-decoration:none}"
    "nav a{background:#243b53;color:#fff}main{padding:24px 16px 60px}"
    ".panel{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:22px;margin:0 0 24px;box-shadow:0 8px 24px rgba(16,42,67,.06)}"
    ".panel-head{display:flex;justify-content:space-between;gap:20px;align-items:flex-start;flex-wrap:wrap}"
    "h2{margin:2px 0 8px;font-size:1.8rem}h3{margin-top:28px}"
    ".kicker{text-transform:uppercase;letter-spacing:.12em;color:var(--accent);font-size:.75rem;font-weight:700}"
    ".metrics{display:flex;gap:10px;flex-wrap:wrap}.metrics span{background:#e6fcf5;padding:9px 12px;border-radius:10px;color:#0b5345}"
    ".downloads{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0}.downloads a{background:#e3f2fd;color:#0b4f6c}"
    ".table-wrap{overflow:auto;border:1px solid var(--line);border-radius:12px}table{width:100%;border-collapse:collapse;min-width:720px}"
    "th,td{padding:10px 12px;text-align:left;border-bottom:1px solid var(--line);white-space:nowrap}"
    "th{background:#f0f4f8;position:sticky;top:0}tr:last-child td{border-bottom:0}.empty{color:var(--muted)}"
    "footer{text-align:center;color:var(--muted);padding:24px}"
)


def render_page(data_dir: Path, now: datetime) -> str:
    sections = []
    refreshed_values = []
    for section in SECTIONS:
        schedule = load_json(data_dir / f"{section['key']}_schedule.json")
        standings = load_json(data_dir / f"{section['key']}_standings_espn.json")
        refreshed_values += [schedule.get("refreshed_at_utc"), standings.get("refreshed_at_utc")]
        sections.append(section_html(section, schedule, standings, now))
    refreshed = max((str(v) for v in refreshed_values if v), default="unknown")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>LindaData Sports Data Hub</title>
<style>
{STYLE}
</style></head><body>
<header><div><h1>Sports Data Hub</h1><p>ESPN public feeds normalized and published from GitHub Actions. Last refreshed {html.escape(refreshed)}.</p><nav><a href="../">World Cup model</a><a href="#basketball">Basketball</a><a href="#baseball">Baseball</a><a href="data/multisport_manifest.json">Manifest</a></nav></div></header>
<main>{''.join(sections)}</main><footer>LindaData - Public summaries only; no API credentials are used or published.</footer>
</body></html>
"""


def main() -> int:
    now = datetime.now(timezone.utc)
    page = render_page(DATA_DIR, now)
    PAGE_PATH.parent.mkdir(parents=True, exist_ok=True)
    PAGE_PATH.write_text(page, encoding="utf-8")
    print(f"Wrote {PAGE_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
