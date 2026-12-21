"""Build the Sports Data Hub page (docs/sports-data/index.html) from ESPN feeds.

Reads the files the publish jobs already write to docs/sports-data/data/:

- {nba,mlb,nfl,nhl,cfb}_schedule.json and _standings_espn.json (multi-sport ESPN job)
- *_live.json and live_manifest.json (live scoreboards job)
- football_fixtures.json and football_standings.json (World Cup job)
- every other file in the folder, listed under "All data files"

and renders one page that reaches all of them, keeping the #basketball and
#baseball anchors so existing links still work. No network access or API key
is needed.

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
    {"anchor": "nfl", "key": "nfl", "label": "NFL Football"},
    {"anchor": "hockey", "key": "nhl", "label": "NHL Hockey"},
    {"anchor": "college-football", "key": "cfb", "label": "College Football"},
]

# live feed key -> label, in display order
LIVE_FEEDS = [
    ("nba", "NBA"),
    ("nfl", "NFL"),
    ("nhl", "NHL"),
    ("cfb", "College Football"),
    ("mlb", "MLB"),
    ("football", "Soccer"),
]
LIVE_LIMIT = 80

# Files from the suspended API-Sports publisher; kept for reference only.
LEGACY_PREFIXES = ("basketball_", "baseball_")

WORLD_CUP_REPORTS = [
    ("../reports/08_matchday_predictions.html", "Predictions and bracket"),
    ("../reports/11_game_archive.html", "Game archive"),
    ("../reports/10_model_challengers.html", "Model challengers"),
    ("../reports/00_data_overview.html", "Data coverage"),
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


LIVE_FIELDS = [
    ("sport_label", "League"),
    ("date_utc", "UTC date"),
    ("status", "Status"),
    ("away_team", "Away"),
    ("away_score", "Score"),
    ("home_team", "Home"),
    ("home_score", "Score"),
]
WORLD_CUP_GAME_FIELDS = [
    ("date_utc", "UTC date"),
    ("status", "Status"),
    ("home_team", "Home"),
    ("home_score", "Score"),
    ("away_team", "Away"),
    ("away_score", "Score"),
]
WORLD_CUP_STANDINGS_FIELDS = [
    ("group", "Group"),
    ("position", "Pos"),
    ("team", "Team"),
    ("played", "Played"),
    ("wins", "W"),
    ("draws", "D"),
    ("losses", "L"),
    ("goal_difference", "GD"),
    ("points", "Pts"),
]


def load_list(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    return [row for row in data if isinstance(row, dict)] if isinstance(data, list) else []


def live_section_html(data_dir: Path) -> tuple[str, list[Any]]:
    rows: list[dict[str, Any]] = []
    links = []
    refreshed = []
    for key, label in LIVE_FEEDS:
        feed = load_json(data_dir / f"{key}_live.json")
        if not feed:
            continue
        refreshed.append(feed.get("refreshed_at_utc"))
        links.append(f'<a href="data/{key}_live.json">{html.escape(label)} live JSON</a>')
        for event in feed.get("events") or []:
            if isinstance(event, dict):
                rows.append(dict(event, sport_label=label, status=event.get("status_short") or event.get("status")))
    rows.sort(key=lambda r: (parse_utc(r.get("date_utc")) or datetime.max.replace(tzinfo=timezone.utc)))
    shown = rows[:LIVE_LIMIT]
    if (data_dir / "live_manifest.json").exists():
        links.append('<a href="data/live_manifest.json">Live manifest</a>')
    newest = max((str(v) for v in refreshed if v), default="")
    note = f"Refreshed {html.escape(newest)}. " if newest else ""
    more = f" Showing the first {LIVE_LIMIT} of {len(rows)}." if len(rows) > LIVE_LIMIT else ""
    body = f"""
<section id="live" class="panel">
  <div class="panel-head"><div><span class="kicker">live</span><h2>Live Scoreboards</h2></div>
  <div class="metrics"><span><b>{len(rows)}</b> games yesterday, today and tomorrow</span></div></div>
  <p>{note}Source: ESPN public scoreboards. The JSON files refresh about every 30 minutes; this table updates once a day with the page.{more}</p>
  <div class="downloads">{''.join(links)}</div>
  {table_html(shown, LIVE_FIELDS, "No live scoreboard files published yet.")}
</section>
"""
    return body, refreshed


def world_cup_section_html(data_dir: Path) -> tuple[str, list[Any]]:
    fixtures = load_list(data_dir / "football_fixtures.json")
    standings = load_list(data_dir / "football_standings.json")
    manifest = load_json(data_dir / "football_manifest.json")
    dated = sorted(fixtures, key=lambda f: str(f.get("date_utc") or ""), reverse=True)
    finished = [f for f in dated if f.get("home_score") is not None]
    final = dated[0] if dated else {}
    champion = ""
    if final and final.get("home_score") is not None and final.get("away_score") is not None:
        try:
            home, away = int(final["home_score"]), int(final["away_score"])
        except (TypeError, ValueError):
            home = away = 0
        if home != away:
            champion = final.get("home_team") if home > away else final.get("away_team")
    standings_sorted = sorted(standings, key=lambda r: (str(r.get("group", "")), int(r.get("position") or 99)))
    downloads = [
        ("data/football_fixtures.json", "Fixtures JSON"),
        ("data/football_standings.json", "Group standings JSON"),
        ("data/football_manifest.json", "Manifest"),
        ("data/model_predictions.json", "Model predictions JSON"),
        ("data/model_champion.json", "Model champion JSON"),
    ]
    links = "".join(
        f'<a href="{href}">{html.escape(label)}</a>' for href, label in downloads if (data_dir / Path(href).name).exists()
    )
    reports = "".join(f'<a href="{href}">{html.escape(label)}</a>' for href, label in WORLD_CUP_REPORTS)
    champion_metric = f"<span><b>{html.escape(str(champion))}</b> champion</span>" if champion else ""
    body = f"""
<section id="world-cup" class="panel">
  <div class="panel-head"><div><span class="kicker">world cup 2026</span><h2>FIFA World Cup 2026</h2></div>
  <div class="metrics"><span><b>{len(finished)}</b> of {len(fixtures)} matches played</span>{champion_metric}</div></div>
  <p>Tournament ran Jun 11 to Jul 19, 2026. Source: ESPN. Refreshed {html.escape(str(manifest.get('refreshed_at_utc') or 'n/a'))}.</p>
  <div class="downloads">{links}</div>
  <div class="downloads">{reports}</div>
  <h3>Last 16 matches</h3>
  {table_html(dated[:16], WORLD_CUP_GAME_FIELDS, "No World Cup fixtures published yet.")}
  <details><summary>Group standings</summary>
  {table_html(standings_sorted, WORLD_CUP_STANDINGS_FIELDS, "No group standings published yet.")}
  </details>
</section>
"""
    return body, [manifest.get("refreshed_at_utc")]


def files_section_html(data_dir: Path) -> str:
    if not data_dir.exists():
        return ""
    files = sorted(p.relative_to(data_dir).as_posix() for p in data_dir.rglob("*") if p.is_file())
    current = [f for f in files if not f.startswith(LEGACY_PREFIXES)]
    legacy = [f for f in files if f.startswith(LEGACY_PREFIXES)]

    def items(names: list[str]) -> str:
        return "".join(f'<li><a href="data/{html.escape(n)}">{html.escape(n)}</a></li>' for n in names)

    legacy_html = (
        f"<h3>Older API-Sports files</h3><p class=\"empty\">No longer updated since the API-Sports account was suspended.</p><ul class=\"files\">{items(legacy)}</ul>"
        if legacy
        else ""
    )
    return f"""
<section id="files" class="panel">
  <div class="panel-head"><div><span class="kicker">downloads</span><h2>All data files</h2></div>
  <div class="metrics"><span><b>{len(files)}</b> files</span></div></div>
  <ul class="files">{items(current)}</ul>
  {legacy_html}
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
    "details{margin-top:18px}summary{cursor:pointer;font-weight:600}"
    ".files{columns:2 260px;padding-left:18px}.files li{margin:4px 0}"
)


def render_page(data_dir: Path, now: datetime) -> str:
    sections = []
    refreshed_values = []
    for section in SECTIONS:
        schedule = load_json(data_dir / f"{section['key']}_schedule.json")
        standings = load_json(data_dir / f"{section['key']}_standings_espn.json")
        refreshed_values += [schedule.get("refreshed_at_utc"), standings.get("refreshed_at_utc")]
        sections.append(section_html(section, schedule, standings, now))
    live_html, live_refreshed = live_section_html(data_dir)
    world_cup_html, world_cup_refreshed = world_cup_section_html(data_dir)
    sections = [live_html] + sections + [world_cup_html, files_section_html(data_dir)]
    refreshed_values += live_refreshed
    refreshed = max((str(v) for v in refreshed_values if v), default="unknown")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>LindaData Sports Data Hub</title>
<style>
{STYLE}
</style></head><body>
<header><div><h1>Sports Data Hub</h1><p>ESPN public feeds normalized and published from GitHub Actions. Last refreshed {html.escape(refreshed)}.</p><nav><a href="#live">Live</a><a href="#basketball">NBA</a><a href="#baseball">MLB</a><a href="#nfl">NFL</a><a href="#hockey">NHL</a><a href="#college-football">College football</a><a href="#world-cup">World Cup</a><a href="#files">All data files</a><a href="../">LindaData home</a></nav></div></header>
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
