"""Offline tests for build_sports_hub_espn.py.

Writes synthetic ESPN-shaped NBA/MLB files to a temp folder and checks the
rendered page. No network access needed.

Run: python scripts/test_build_sports_hub_espn.py
"""

from __future__ import annotations

import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_sports_hub_espn import render_page, select_games  # noqa: E402

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)


def game(game_id: str, date: str, status: str, code: str) -> dict:
    return {
        "game_id": game_id, "date_utc": date, "status": status, "status_code": code,
        "away_team": f"Away {game_id}", "home_team": f"Home <{game_id}>",
        "away_score": 100 if code == "FT" else None, "home_score": 99 if code == "FT" else None,
        "season": "2027", "sport": "nba",
    }


def test_select_games_orders_recent_then_upcoming() -> None:
    events = [
        game("a", "2026-12-18T00:00Z", "Final", "FT"),
        game("b", "2026-12-19T00:00Z", "Final", "FT"),
        game("c", "2026-12-22T00:00Z", "Scheduled", "NS"),
        game("d", "2026-12-21T00:00Z", "Scheduled", "NS"),
        {"game_id": "bad", "date_utc": ""},
    ]
    ids = [g["game_id"] for g in select_games(events, NOW)]
    assert ids == ["b", "a", "d", "c"], ids


def test_render_page_with_offseason_and_escaping() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        (data / "nba_schedule.json").write_text(json.dumps({
            "dates_requested": "20261212-20270102", "refreshed_at_utc": "2026-12-19T15:07:40Z",
            "events": [game("a", "2026-12-18T00:00Z", "Final", "FT")],
        }))
        (data / "nba_standings_espn.json").write_text(json.dumps({
            "refreshed_at_utc": "2026-12-19T15:07:40Z",
            "standings": [{"position": 1, "group": "East", "team": "Team X", "played": 29,
                           "wins": 20, "losses": 9, "percentage": 0.6896}],
        }))
        (data / "mlb_schedule.json").write_text(json.dumps({
            "dates_requested": "20261212-20270102", "refreshed_at_utc": "2026-12-19T15:07:40Z", "events": [],
        }))
        page = render_page(data, NOW)
    assert 'id="basketball"' in page and 'id="baseball"' in page
    assert "Home &lt;a&gt;" in page
    assert "0.690" in page
    assert "offseason" in page
    assert "No standings published yet." in page
    assert "Last refreshed 2026-12-19T15:07:40Z" in page
    assert "API-Sports" not in page


if __name__ == "__main__":
    test_select_games_orders_recent_then_upcoming()
    test_render_page_with_offseason_and_escaping()
    print("ok")
