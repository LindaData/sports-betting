"""Offline tests for the World Cup ESPN date handling in publish_football_espn.py."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import publish_football_espn as pf  # noqa: E402


def test_default_window_is_tournament():
    assert pf.DEFAULT_DATES == f"{pf.SEASON}0611-{pf.SEASON}0719"
    assert len(pf.window_days(pf.DEFAULT_DATES)) == 39


def test_single_day_window():
    assert pf.window_days("20260719") == ["20260719"]


def test_falls_back_to_per_day(monkeypatch):
    calls = []

    def fake_fetch(url):
        calls.append(url)
        if "dates=20260718-20260719" in url:
            raise RuntimeError("HTTP 400")
        return {"events": [{"id": "final"}]}

    monkeypatch.setattr(pf, "fetch_json", fake_fetch)
    payload = pf.fetch_scoreboard("20260718-20260719")
    assert [e["id"] for e in payload["events"]] == ["final"]  # de-duplicated
    assert len(calls) == 3


def test_range_used_when_it_works(monkeypatch):
    monkeypatch.setattr(pf, "fetch_json", lambda url: {"events": [{"id": "a"}, {"id": "b"}]})
    assert len(pf.fetch_scoreboard("20260611-20260719")["events"]) == 2
