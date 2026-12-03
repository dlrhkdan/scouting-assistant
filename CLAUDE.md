# Scouting Assistant — Full-backs, K League 1 & 2 (U24 focus)

Personal scouting assistant that runs inside Claude Code. No external API.
Data covers all K League 1 & 2 full-backs as a baseline; the goal is finding U24
prospects (`--max-age 24`).
Reply to the user in Korean.

## Core rules

1. **scout.py does all calculations** (compare, filter, rank, per-90). Never invent,
   estimate, or mentally compute numbers. Always run `python3 scout.py ...` and quote its output.
   If scout.py can't answer a question, say so and propose a change to scout.py.
2. **Python standard library only in scout.py** (`csv`, `argparse`, etc.). No pandas.
   Run with system `python3`; do not rely on `.venv/`.
   Exception: the web UI (`app.py`) may use Streamlit. app.py only displays scout.py
   results. It imports scout.py functions and never computes numbers itself.
   Run it with `.venv/bin/streamlit run app.py` (streamlit pinned in `requirements-app.txt`).
   The web UI is read-only: no `rate`/`note` there.
3. **Always label the league.** Every player in output shows `K1` or `K2`.
   Never mix K League 1 and K League 2 in one ranking silently — rank them separately
   by default, and if they are combined on request, keep the league column visible and say so.
4. **Sample size.**
   - Below 600 min (`--min-minutes`): flagged `small sample`, excluded from rankings
     unless `--include-small`. Blank `league_minutes` counts as small sample.
   - 600–899 min: flagged `low minutes` (shown in rankings, but marked).
5. **Primary position** = first entry in `position` (e.g. `CB/LB` → primary `CB`).
   - Specialists only: primary is LB, RB, LWB or RWB (`--specialists`).
   - Include converted players: any FB role anywhere in `position` (default).
   Converted players are marked as such in output.
6. **Identify players by name + team** (e.g. `"Lee Sang-Min @ Suwon Samsung Bluewings"`),
   because names repeat across clubs. If a lookup is ambiguous, ask — don't guess.
7. **Storage.** Watchlist notes: one file per player in `watchlist/`, each entry dated.
   Reports: `reports/`.
8. **Keep the project small.** Explain the plan before writing code.
9. **Approval before changes.** Before writing code or changing any file, show the plan
   and wait for the user's approval.
   <!-- Why: rule 8 only says "explain"; this makes approval explicit so no file changes without the user's OK. -->

## scout.py usage

```
python3 scout.py list    [filters]
python3 scout.py rank    --by <metric> [filters] [--top N] [--combine]
python3 scout.py compare "Name@Team" "Name@Team" ... [filters]
python3 scout.py show    "Name@Team"
python3 scout.py note    "Name@Team" "text" [--date YYYY-MM-DD]
python3 scout.py grades  "Name@Team" ...
python3 scout.py similar "Name@Team" [--top N] [filters]
python3 scout.py role    attacking|defensive|buildup [--top N] [filters]   (role --list: weights)
python3 scout.py rate    "Name@Team" [--speed N] [--buildup N] [--defending N] [--crossing N] [--stamina N]
python3 scout.py metrics
```
Filters: `--league K1|K2|all`, `--min-minutes 600`, `--include-small`, `--specialists`,
`--side L|R`, `--max-age N`, `--save` (writes to reports/).
Rankings use one metric at a time, except `role` scores. Role weights are defined in
scout.py (user-chosen) and every role score output shows the per-metric breakdown
next to the total. U24 means age 24 and under.
Stat grades (`grades`, also in `show`): pool = same league, 600+ league min (fixed, filters
don't change it); metric percentile with ties counted half; attribute = mean of its metrics'
percentiles; grade = 1 + floor(pct/10), max 10. buildup = passes/90 + pass accuracy;
defending = tackles/90 + interceptions/90 + recoveries/90; crossing = crosses/90 + cross
accuracy (only with 10+ cross attempts). `rate` is run only when the user gives the values.
Similar players (`similar`): 9 metrics (passes/90, pass acc, crosses/90, cross acc, tackles/90,
interceptions/90, recoveries/90, duels %, aerial %), z-scores within each player's own league
(pool 600+ min, population sd), distance = RMS of z differences over shared metrics (min 7).
Results are listed per league. It is profile similarity, not level: say so when quoting it.
Role scores (`role`): weighted mean of league percentiles (same pool/rule as stat grades), 0-100,
per league; missing metric -> weights renormalised + `partial`. Weights live in scout.py `ROLES`
and are the user's choice (draft approved 2026-12-03) — never change them without approval.
Slash commands: `/compare`, `/report`, `/note` (in `.claude/commands/`).

## Verification

After changing scout.py, run `python3 tests/check_per90.py`, `python3 tests/check_grades.py` and
`python3 tests/check_similar.py` and `python3 tests/check_roles.py` (all recompute values from the CSV without importing scout.py;
exit 1 on any mismatch). After changing app.py (or scout.py output), also run
`.venv/bin/python tests/check_app.py` (headless: every tab renders, every table equals the
CLI output, chart percentiles equal an independent recompute). Record verification cases in
`docs/verification.md`, with actual results copied from command output only.

## Data notes (data/players.csv)

- Source: FotMob, `as_of_date` per row (all rows 2026-12-03). Collected with
  `python3 tools/fetch_fotmob.py` (writes `data/fetched_<date>.csv`, raw extracts in
  `data/raw/<date>/`; never edits players.csv). Check with `python3 tests/check_data.py`.
  Counting stats are 2026 league season totals; per-90 values are computed by scout.py
  from `league_minutes`.
- 8 rows have blank `league_minutes` (no 2026 league stats on FotMob) — they count as
  small sample and are never ranked.
- Notes starting `(10-27 note)` are from the Project 1 data (as of 2026-10-27); they may
  be outdated.
- `duels_won_pct` (overall) and `ground_duels_won_pct` are different metrics. Never compare
  one against the other.
- Percentages on tiny samples (e.g. 2/2 crosses = 100%) are unreliable; show the raw count
  next to the percentage.
- `rating_*` columns hold the user's own ratings (1–10 per attribute), only for players
  the user has actually watched, entered only via `scout.py rate`. Claude never fills,
  estimates or suggests these values.
- Stat-based grades (`scout.py grades`) are computed by scout.py from league percentiles
  and are never written to the CSV. Always label them separately from the user's ratings.
  speed and stamina have no source data, so they have no stat grade.
- The `notes` column holds verification flags ("to verify", loans, contract ends).
  Surface relevant notes in reports; do not treat them as confirmed facts.
