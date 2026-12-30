# Current Model Data Status

Last refreshed: 2026-12-30T02:38:11.907093Z.

Refresh profile: `free-refresh`.

## Short Answer

The local refresh pipeline rebuilds the modeling database, metadata, diagnostics,
model outputs, and shareable Quarto reports. The public site presents summarized
results only; raw datasets and access files are kept out of the published site.

## Stored In DuckDB

Database:

```text
data/processed/world_cup.duckdb
```

Metadata exports:

```text
data/processed/metadata/table_inventory.csv
data/processed/metadata/column_inventory.csv
```

## Table Counts

| Table/View | Rows |
| --- | --- |
| `agg_news_query_counts_gdelt` | 4 |
| `agg_player_international_goals` | 15826 |
| `agg_team_elo_latest` | 337 |
| `agg_team_history` | 337 |
| `agg_team_recent_form` | 266 |
| `api_football_fixture_events` | 0 |
| `api_football_fixture_lineups` | 0 |
| `api_football_fixture_predictions` | 0 |
| `api_football_world_cup_fixtures` | 0 |
| `api_football_world_cup_injuries` | 0 |
| `api_football_world_cup_leagues` | 0 |
| `api_football_world_cup_odds` | 0 |
| `api_football_world_cup_players` | 0 |
| `api_football_world_cup_standings` | 0 |
| `api_football_world_cup_team_match_frame` | 0 |
| `api_football_world_cup_teams` | 0 |
| `dim_2026_world_cup_squad_players` | 1248 |
| `dim_locations_from_results` | 2233 |
| `dim_player_wikidata` | 1248 |
| `fact_2026_world_cup_fixture_times` | 0 |
| `fact_2026_world_cup_fixtures` | 104 |
| `fact_fixture_weather_hourly_open_meteo` | 0 |
| `fact_international_matches_team_long` | 100186 |
| `fact_news_articles_gdelt` | 43 |
| `fact_player_goals` | 47914 |
| `fact_team_elo_match_history` | 100186 |
| `film_study_clips` | 0 |
| `film_study_event_transitions` | 0 |
| `film_study_events_enriched` | 0 |
| `film_study_match_features` | 0 |
| `film_study_possessions` | 0 |
| `film_study_tags` | 0 |
| `film_study_zone_summary` | 0 |
| `football_data_matches` | 0 |
| `odds_snapshots` | 0 |
| `raw_manifests` | 1 |
| `raw_snapshot_files` | 11 |
| `seed_venues` | 16 |
| `stg_international_goalscorers` | 47914 |
| `stg_international_results` | 50093 |
| `stg_international_shootouts` | 734 |
| `vw_2026_fixture_model_frame` | 104 |
| `vw_2026_squad_player_enriched` | 1248 |
| `vw_2026_squad_player_features` | 1248 |
| `vw_2026_team_model_features` | 48 |
| `vw_api_football_team_match_model_frame` | 0 |
| `vw_fixture_weather_signals` | 0 |
| `vw_goals_linear_model_frame` | 98888 |
| `vw_news_query_signals` | 4 |
| `vw_recent_team_form` | 266 |
| `vw_result_ordinal_model_frame` | 98888 |
| `vw_team_match_results` | 100186 |
| `weather_hourly` | 0 |

## Latest Raw Snapshot Sources

| Source | Status | Detail |
| --- | --- | --- |
| api-football | skipped | API_FOOTBALL_KEY is not set |
| football-data | skipped | FOOTBALL_DATA_TOKEN is not set |
| odds | skipped | THE_ODDS_API_KEY is not set |
| official-fifa | pulled | 200 |
| public | pulled | 200, 404 |
| wikimedia | pulled | 200 |

## Refresh Steps

| Step | Status | Seconds |
| --- | --- | --- |
| Fetch raw source snapshots | ok | 4.128 |
| Build processed public CSVs | ok | 4.793 |
| Fetch Wikidata player enrichment | ok | 3.937 |
| Fetch Open-Meteo fixture weather | failed | 36.702 |
| Fetch GDELT news metadata | ok | 833.65 |
| Build DuckDB | ok | 2.779 |
| Export DuckDB metadata | ok | 1.432 |
| Fit goals model | ok | 2.143 |
| Fit Poisson goals model | ok | 3.733 |
| Fit ordinal result model | ok | 3.342 |
| Fit KNN similarity model | ok | 9.023 |
| Fit stepwise and tree challengers | ok | 2.197 |
| Fit expanded model suite | ok | 18.104 |
| Build expanded feature population | ok | 40.625 |
| Fit population expansion models | ok | 18.196 |
| Run distribution diagnostics | ok | 3.719 |
| Run regression diagnostics | ok | 2.335 |
| Score 2026 fixtures | ok | 1.578 |
| Build matchday prediction board | ok | 1.302 |
| Build local recording registry | ok | 1.162 |
| Build game archive | ok | 1.218 |
| Simulate World Cup champion probabilities | ok | 1.704 |
| Render R Markdown reports | failed | 3.093 |

## Public Artifacts Updated

- `docs/.nojekyll`

## Data Coverage Summary

| Area | Current role |
| --- | --- |
| Historical match results | Regression training data |
| Team strength history | Pre-match strength and opponent-strength features |
| 2026 fixtures and venues | Fixture scoring frame |
| Weather and news metadata | Context features and diagnostics |
| Football API enrichment | Coverage metadata now; richer match/player fields when populated |

## Planned Enrichment

The model is designed to add lineups, player availability, player-match statistics,
event detail, and market-implied probabilities as structured coverage expands.

## Failed Steps

- `Fetch Open-Meteo fixture weather` failed. See `data/processed/update_runs/20261230T023811Z/fetch_open-meteo_fixture_weather.stderr.log` and `data/processed/update_runs/20261230T023811Z/fetch_open-meteo_fixture_weather.stdout.log`.
- `Render R Markdown reports` failed. See `data/processed/update_runs/20261230T023811Z/render_r_markdown_reports.stderr.log` and `data/processed/update_runs/20261230T023811Z/render_r_markdown_reports.stdout.log`.
