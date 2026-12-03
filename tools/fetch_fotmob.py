#!/usr/bin/env python3
"""Fetch all K League 1 & 2 full-backs from FotMob into a CSV shaped like data/players.csv.

Numbers are copied from the JSON embedded in FotMob pages; nothing is estimated.
The only derived values are `age` (from birth date and as_of_date) and `position`
(FotMob position codes joined with '/'). Standard library only.

    python3 tools/fetch_fotmob.py              # writes data/fetched_<today>.csv
    python3 tools/fetch_fotmob.py --refresh    # ignore cached raw files

Steps: league pages -> team list -> squad pages -> players with LB/RB/LWB/RWB ->
player pages. Players whose source link is in data/players.csv are fetched too
(they may have left their squad). data/players.csv is never modified.
Raw extracts are cached in data/raw/<date>/ so each number can be traced back.
"""
import argparse
import csv
import datetime
import json
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAYERS = os.path.join(ROOT, "data", "players.csv")
LEAGUE_PAGES = {"K League 1": 9080, "K League 2": 9116}
SEASON = "2026"
FB_ROLES = {"LB", "RB", "LWB", "RWB"}
DELAY = 2.0  # seconds between requests
UA = "Mozilla/5.0 (personal scouting project)"

COLUMNS = [
    "name", "team", "league", "position", "foot", "birth_date", "age", "height_cm",
    "market_value_eur", "league_apps", "league_starts", "league_minutes", "all_minutes",
    "goals", "assists", "avg_rating", "pass_acc_pct", "successful_passes", "crosses_acc_pct",
    "successful_crosses", "duels_won_pct", "ground_duels_won_pct", "aerial_duels_won_pct",
    "tackles", "interceptions", "recoveries", "rating_speed", "rating_buildup",
    "rating_defending", "rating_crossing", "rating_stamina", "source", "as_of_date", "notes",
]
# FotMob season stat title -> CSV column (copied as shown on the page)
STAT_MAP = {
    "Accurate passes": "successful_passes",
    "Pass accuracy": "pass_acc_pct",
    "Successful crosses": "successful_crosses",
    "Cross accuracy": "crosses_acc_pct",
    "Duels won %": "duels_won_pct",
    "Ground duels won %": "ground_duels_won_pct",
    "Aerials won %": "aerial_duels_won_pct",
    "Tackles": "tackles",
    "Interceptions": "interceptions",
    "Recoveries": "recoveries",
}
# FotMob main-league summary title -> CSV column
MAIN_MAP = {
    "Matches": "league_apps", "Started": "league_starts", "Minutes played": "league_minutes",
    "Goals": "goals", "Assists": "assists", "Rating": "avg_rating",
}
COMPARE_COLS = [c for c in COLUMNS if c not in ("as_of_date", "notes", "source", "all_minutes",
                                                "foot", "height_cm") and not c.startswith("rating_")]

_last = [0.0]


def get_page(url):
    wait = DELAY - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            html = r.read().decode("utf-8", "replace")
    finally:
        _last[0] = time.time()
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise ValueError("no __NEXT_DATA__ in page")
    return json.loads(m.group(1))["props"]["pageProps"]


def cached(raw_dir, name, refresh, fetch):
    path = os.path.join(raw_dir, name + ".json")
    if not refresh and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    data = fetch()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return data


def find_key(o, key):
    if isinstance(o, dict):
        if key in o:
            return o[key]
        o = list(o.values())
    if isinstance(o, list):
        for v in o:
            r = find_key(v, key)
            if r is not None:
                return r
    return None


def league_teams(league_id):
    pp = get_page(f"https://www.fotmob.com/leagues/{league_id}/overview")
    teams = {}

    def walk(o):
        if isinstance(o, dict):
            if "id" in o and "name" in o and "/teams/" in str(o.get("pageUrl", "")):
                teams[str(o["id"])] = {"name": o["name"], "url": o["pageUrl"]}
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(pp.get("table"))
    return {"league_id": league_id, "season": pp["details"].get("selectedSeason"), "teams": teams}


def squad(team_id, team_url):
    pp = get_page("https://www.fotmob.com" + team_url.replace("/overview/", "/squad/"))
    s = find_key(pp, "squad")
    groups = s["squad"] if isinstance(s, dict) else s
    members = []
    for g in groups:
        for m in g.get("members", []):
            members.append({"id": str(m.get("id")), "name": m.get("name"), "group": g.get("title"),
                            "positions": m.get("positionIdsDesc")})
    return {"team_id": team_id, "members": members}


def player(pid):
    d = get_page(f"https://www.fotmob.com/players/{pid}")["data"]
    fs = d.get("firstSeasonStats") or {}
    return {
        "id": d.get("id"), "name": d.get("name"),
        "birthDate": (d.get("birthDate") or {}).get("utcTime"),
        "primaryTeam": d.get("primaryTeam"),
        "playerInformation": d.get("playerInformation"),
        "positionDescription": d.get("positionDescription"),
        "mainLeague": d.get("mainLeague"),
        "statSeasons": d.get("statSeasons"),
        "statsSection": (fs.get("statsSection") or {}).get("items"),
    }


def fmt_num(v):
    if v is None or v == "":
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def build_row(p, league, position, pos_note, as_of):
    row = dict.fromkeys(COLUMNS, "")
    notes = [pos_note]
    team = p.get("primaryTeam") or {}
    row.update(name=p["name"], team=team.get("teamName", ""), league=league or "",
               position=position, source=f"fotmob.com/players/{p['id']}", as_of_date=as_of)
    if team.get("onLoan"):
        notes.append("on loan (FotMob)")
    if p.get("birthDate"):
        b = datetime.date.fromisoformat(p["birthDate"][:10])
        d = datetime.date.fromisoformat(as_of)
        row["birth_date"] = b.isoformat()
        row["age"] = str(d.year - b.year - ((d.month, d.day) < (b.month, b.day)))
    for item in p.get("playerInformation") or []:
        title, val = item.get("title"), item.get("value") or {}
        if title == "Market value" and val.get("numberValue") is not None:
            row["market_value_eur"] = fmt_num(val["numberValue"])
        elif title == "Height" and val.get("numberValue") is not None:
            row["height_cm"] = fmt_num(val["numberValue"])
        elif title == "Preferred foot" and val.get("fallback"):
            row["foot"] = str(val["fallback"]).capitalize()

    main = p.get("mainLeague") or {}
    # match by league id: after the split FotMob renames the league
    # ("K-League 1 Final Group A") but keeps id 9080 and season-total stats
    main_league = next((k for k, v in LEAGUE_PAGES.items() if v == main.get("leagueId")), None)
    first = ((p.get("statSeasons") or [{}])[0].get("tournaments") or [{}])[0]
    first_season = (p.get("statSeasons") or [{}])[0].get("seasonName")
    if main_league != league or str(main.get("season")) != SEASON:
        notes.append(f"FotMob main league is '{main.get('leagueName')} {main.get('season')}', "
                     f"not {league} {SEASON}: league stats left blank")
        return row, notes
    for s in main.get("stats") or []:
        col = MAIN_MAP.get(s.get("title"))
        if col:
            row[col] = fmt_num(s.get("value"))
    if first_season == SEASON and first.get("tournamentId") == main.get("leagueId"):
        for g in p.get("statsSection") or []:
            for s in g.get("items", []):
                col = STAT_MAP.get(s.get("title"))
                if col:
                    row[col] = fmt_num(s.get("statValue"))
    else:
        notes.append(f"detailed stats block is '{first.get('name')} {first_season}', not "
                     f"{league} {SEASON}: detailed stats left blank")
    if not row["league_minutes"]:
        notes.append("no league minutes on FotMob")
    return row, notes


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--refresh", action="store_true", help="re-download even if cached today")
    ap.add_argument("--date", default=datetime.date.today().isoformat(), help="as_of_date (default today)")
    args = ap.parse_args()
    as_of = args.date
    raw = os.path.join(ROOT, "data", "raw", as_of)
    os.makedirs(raw, exist_ok=True)
    out_path = os.path.join(ROOT, "data", f"fetched_{as_of}.csv")
    failures = []

    # 1. teams per league
    team_league, teams = {}, {}
    for league, lid in LEAGUE_PAGES.items():
        info = cached(raw, f"league_{lid}", args.refresh, lambda: league_teams(lid))
        if str(info["season"]) != SEASON:
            sys.exit(f"{league}: page season is {info['season']}, expected {SEASON}")
        print(f"{league}: {len(info['teams'])} teams")
        for tid, t in info["teams"].items():
            team_league[tid], teams[tid] = league, t

    # 2. squads -> full-back candidates
    candidates = {}  # pid -> (league, position, note)
    no_position = []
    for tid, t in teams.items():
        try:
            sq = cached(raw, f"squad_{tid}", args.refresh, lambda: squad(tid, t["url"]))
        except Exception as e:  # keep going; report at the end
            failures.append(f"squad {t['name']}: {e}")
            continue
        for m in sq["members"]:
            if m["group"] in ("coach", "keepers"):
                continue
            roles = [r.strip() for r in (m["positions"] or "").split(",") if r.strip()]
            if not roles:
                no_position.append(f"{m['name']} @ {t['name']}")
            elif any(r in FB_ROLES for r in roles):
                candidates[m["id"]] = (team_league[tid], "/".join(roles), "position from squad page")
    print(f"Full-back candidates from squads: {len(candidates)}")

    # 3. existing players.csv sources not found in squads
    existing = {}
    if os.path.exists(PLAYERS):
        with open(PLAYERS, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                m = re.search(r"players/(\d+)", r["source"])
                if m:
                    existing[m.group(1)] = r
    extra = [pid for pid in existing if pid not in candidates]
    print(f"Existing players.csv rows not in a current squad as full-back: {len(extra)}")

    # 4. player pages
    rows, removed_fb = [], []
    todo = list(candidates) + extra
    for n, pid in enumerate(todo, 1):
        try:
            p = cached(raw, f"player_{pid}", args.refresh, lambda: player(pid))
        except Exception as e:
            failures.append(f"player {pid}: {e}")
            continue
        if pid in candidates:
            league, position, pos_note = candidates[pid]
        else:
            team_id = str((p.get("primaryTeam") or {}).get("teamId"))
            league = team_league.get(team_id)
            pd = p.get("positionDescription") or {}
            pos = sorted(pd.get("positions") or [], key=lambda x: (not x.get("isMainPosition"), -(x.get("occurences") or 0)))
            position = "/".join(x["strPosShort"]["label"] for x in pos if x.get("strPosShort"))
            pos_note = "position from player page (not a full-back in current squad list)"
            if not any(r in FB_ROLES for r in position.split("/")):
                removed_fb.append(f"{p['name']} @ {(p.get('primaryTeam') or {}).get('teamName')} "
                                  f"(was {existing[pid]['position']}, now '{position or 'none'}')")
            if league is None:
                pos_note += "; current team is not in K League 1/2"
        row, notes = build_row(p, league, position, pos_note, as_of)
        row["notes"] = "; ".join(notes)
        rows.append((pid, row))
        if n % 20 == 0:
            print(f"  players fetched: {n}/{len(todo)}")

    rows.sort(key=lambda x: (x[1]["league"], x[1]["team"], x[1]["name"]))
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for _, r in rows:
            w.writerow(r)

    # 5. report
    print(f"\nWrote {os.path.relpath(out_path, ROOT)}: {len(rows)} rows")
    for lg in LEAGUE_PAGES:
        print(f"  {lg}: {sum(1 for _, r in rows if r['league'] == lg)}")
    print(f"  league blank (team not in K League 1/2): {sum(1 for _, r in rows if not r['league'])}")
    same, changed = [], []
    for pid, r in rows:
        old = existing.get(pid)
        if not old:
            continue
        diffs = [f"{c}: {old[c] or '-'} -> {r[c] or '-'}" for c in COMPARE_COLS if (old[c] or "").strip() != r[c]]
        (changed if diffs else same).append((r, diffs))
    print(f"\nExisting players: {len(same)} unchanged, {len(changed)} changed since players.csv")
    for r, diffs in changed:
        print(f"  {r['name']} @ {r['team']}: " + "; ".join(diffs))
    if removed_fb:
        print("\nExisting players with no full-back role on FotMob now:")
        for s in removed_fb:
            print("  " + s)
    if no_position:
        print(f"\nSquad members skipped, no position listed ({len(no_position)}): " + ", ".join(no_position))
    if failures:
        print("\nFAILED:")
        for s in failures:
            print("  " + s)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
