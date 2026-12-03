#!/usr/bin/env python3
"""Check a players CSV for format and consistency problems before it is used or merged.

Does not import scout.py and does not change any file. Standard library only.

Run: python3 tests/check_data.py [path]      (default: data/players.csv)
Exit code: 0 = no errors (warnings allowed), 1 = errors found, 2 = file unreadable.

ERROR = the row is wrong and must be fixed.
WARN  = possibly fine, but look at it (e.g. stats with blank league minutes).
"""
import collections
import csv
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = os.path.join(ROOT, "data", "players.csv")

COLUMNS = [
    "name", "team", "league", "position", "foot", "birth_date", "age", "height_cm",
    "market_value_eur", "league_apps", "league_starts", "league_minutes", "all_minutes",
    "goals", "assists", "avg_rating", "pass_acc_pct", "successful_passes", "crosses_acc_pct",
    "successful_crosses", "duels_won_pct", "ground_duels_won_pct", "aerial_duels_won_pct",
    "tackles", "interceptions", "recoveries", "rating_speed", "rating_buildup",
    "rating_defending", "rating_crossing", "rating_stamina", "source", "as_of_date", "notes",
]
REQUIRED = ["name", "team", "league", "position", "birth_date", "age", "source", "as_of_date"]
LEAGUES = {"K League 1", "K League 2"}
FEET = {"", "Left", "Right", "Both"}
FB_ROLES = {"LB", "RB", "LWB", "RWB"}
INT_COLS = ["age", "height_cm", "market_value_eur", "league_apps", "league_starts", "league_minutes",
            "all_minutes", "goals", "assists", "successful_passes", "successful_crosses",
            "tackles", "interceptions", "recoveries"]
PCT_COLS = ["pass_acc_pct", "crosses_acc_pct", "duels_won_pct", "ground_duels_won_pct",
            "aerial_duels_won_pct"]
RATING_COLS = [c for c in COLUMNS if c.startswith("rating_")]
LEAGUE_STAT_COLS = ["goals", "assists", "avg_rating", "pass_acc_pct", "successful_passes",
                    "crosses_acc_pct", "successful_crosses", "duels_won_pct",
                    "ground_duels_won_pct", "aerial_duels_won_pct", "tackles",
                    "interceptions", "recoveries"]
# pct column -> its success-count column: a percentage without the count can't show "n/attempts"
PCT_COUNT = {"pass_acc_pct": "successful_passes", "crosses_acc_pct": "successful_crosses"}


def parse_date(s):
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        return None


def age_on(birth, day):
    return day.year - birth.year - ((day.month, day.day) < (birth.month, birth.day))


def check(path):
    errors, warns = [], []

    def err(line, msg):
        errors.append(f"line {line}: {msg}")

    def warn(line, msg):
        warns.append(f"line {line}: {msg}")

    try:
        f = open(path, encoding="utf-8", newline="")
    except OSError as e:
        print(f"Cannot read {path}: {e}", file=sys.stderr)
        sys.exit(2)
    with f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header is None:
            print(f"{path}: empty file", file=sys.stderr)
            sys.exit(2)
        if header != COLUMNS:
            missing = [c for c in COLUMNS if c not in header]
            extra = [c for c in header if c not in COLUMNS]
            msg = "header does not match players.csv"
            if missing:
                msg += f"; missing: {', '.join(missing)}"
            if extra:
                msg += f"; unexpected: {', '.join(extra)}"
            if not missing and not extra:
                msg += "; same columns but different order"
            print(f"ERROR line 1: {msg}")
            print("\nResult: FAIL (header must match before rows can be checked)")
            sys.exit(1)
        rows = []
        for line, values in enumerate(reader, start=2):
            if not any(v.strip() for v in values):
                continue
            if len(values) != len(COLUMNS):
                err(line, f"{len(values)} fields, expected {len(COLUMNS)} (check commas/quotes)")
                continue
            rows.append((line, dict(zip(COLUMNS, values))))

    seen_id, seen_src = {}, {}
    as_of_counts = collections.Counter(r["as_of_date"].strip() for _, r in rows)
    main_as_of = as_of_counts.most_common(1)[0][0] if rows else ""

    for line, r in rows:
        r = {k: v.strip() for k, v in r.items()}
        who = f"{r['name']} @ {r['team']}"

        for c in REQUIRED:
            if not r[c]:
                err(line, f"{who}: '{c}' is empty")
        if r["league"] and r["league"] not in LEAGUES:
            err(line, f"{who}: league '{r['league']}' must be 'K League 1' or 'K League 2'")
        if r["foot"] not in FEET:
            err(line, f"{who}: foot '{r['foot']}' must be blank, Left, Right or Both")

        roles = [x.strip() for x in r["position"].split("/") if x.strip()]
        if r["position"] and not any(x in FB_ROLES for x in roles):
            err(line, f"{who}: position '{r['position']}' has no full-back role (LB/RB/LWB/RWB)")
        if any(not x.isalpha() or not x.isupper() for x in roles):
            err(line, f"{who}: position '{r['position']}' should look like 'RB/RWB'")

        # numbers
        ints = {}
        for c in INT_COLS:
            if r[c]:
                try:
                    ints[c] = int(r[c])
                except ValueError:
                    err(line, f"{who}: {c} '{r[c]}' is not a whole number")
                    continue
                if ints[c] < 0:
                    err(line, f"{who}: {c} is negative ({r[c]})")
        for c in PCT_COLS:
            if r[c]:
                try:
                    v = float(r[c])
                except ValueError:
                    err(line, f"{who}: {c} '{r[c]}' is not a number")
                    continue
                if not 0 <= v <= 100:
                    err(line, f"{who}: {c} {r[c]} is outside 0-100")
                count_col = PCT_COUNT.get(c)
                if count_col and not r[count_col]:
                    warn(line, f"{who}: {c} given but {count_col} is blank")
        if r["avg_rating"]:
            try:
                if not 0 <= float(r["avg_rating"]) <= 10:
                    err(line, f"{who}: avg_rating {r['avg_rating']} is outside 0-10")
            except ValueError:
                err(line, f"{who}: avg_rating '{r['avg_rating']}' is not a number")
        for c in RATING_COLS:
            if r[c] and (not r[c].isdigit() or not 1 <= int(r[c]) <= 10):
                err(line, f"{who}: {c} '{r[c]}' must be a whole number 1-10 (or blank)")

        # minutes / appearances
        apps, starts, mins = ints.get("league_apps"), ints.get("league_starts"), ints.get("league_minutes")
        if apps is not None and starts is not None and starts > apps:
            err(line, f"{who}: league_starts {starts} > league_apps {apps}")
        if mins is not None and apps is not None and mins > apps * 90:
            warn(line, f"{who}: league_minutes {mins} > league_apps {apps} x 90 = {apps * 90}")
        if mins is not None and mins > 0 and apps == 0:
            err(line, f"{who}: league_minutes {mins} but league_apps 0")
        if mins is None and any(r[c] for c in LEAGUE_STAT_COLS):
            warn(line, f"{who}: stats present but league_minutes blank "
                       "(counts as small sample; explain the source in notes)")
        if mins is not None and ints.get("all_minutes") is not None and ints["all_minutes"] < mins:
            err(line, f"{who}: all_minutes {ints['all_minutes']} < league_minutes {mins}")

        # dates / age
        birth, as_of = parse_date(r["birth_date"]), parse_date(r["as_of_date"])
        if r["birth_date"] and birth is None:
            err(line, f"{who}: birth_date '{r['birth_date']}' is not YYYY-MM-DD")
        if r["as_of_date"] and as_of is None:
            err(line, f"{who}: as_of_date '{r['as_of_date']}' is not YYYY-MM-DD")
        if birth and as_of and "age" in ints and age_on(birth, as_of) != ints["age"]:
            err(line, f"{who}: age {ints['age']} but birth_date {birth} gives {age_on(birth, as_of)} "
                      f"on as_of_date {as_of}")
        if r["as_of_date"] and r["as_of_date"] != main_as_of:
            warn(line, f"{who}: as_of_date {r['as_of_date']} differs from most rows ({main_as_of})")

        # duplicates
        key = (r["name"].lower(), r["team"].lower())
        if key in seen_id:
            err(line, f"{who}: duplicate name+team (also line {seen_id[key]})")
        else:
            seen_id[key] = line
        if r["source"]:
            if not r["source"].startswith("fotmob.com/players/"):
                warn(line, f"{who}: source '{r['source']}' is not a fotmob.com/players/ link")
            if r["source"] in seen_src:
                warn(line, f"{who}: same source as line {seen_src[r['source']]} (same player twice?)")
            else:
                seen_src[r["source"]] = line

    names = collections.defaultdict(set)
    for _, r in rows:
        names[r["name"].strip().lower()].add(r["team"].strip())
    same_name = sorted(n for n, teams in names.items() if len(teams) > 1)

    by_league = collections.Counter(r["league"].strip() for _, r in rows)
    print(f"File: {os.path.relpath(path, ROOT) if path.startswith(ROOT) else path}")
    print(f"Rows: {len(rows)} (" + ", ".join(f"{k}: {v}" for k, v in sorted(by_league.items())) + ")")
    print(f"as_of_date values: " + ", ".join(f"{k} ({v})" for k, v in sorted(as_of_counts.items())))
    blank_min = sum(1 for _, r in rows if not r["league_minutes"].strip())
    print(f"Blank league_minutes: {blank_min}")
    if same_name:
        print("Same name at different clubs (use Name@Team): " + ", ".join(same_name))
    print()
    for e in errors:
        print("ERROR " + e)
    for w in warns:
        print("WARN  " + w)
    print(f"\nResult: {'FAIL' if errors else 'PASS'} - {len(errors)} errors, {len(warns)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(check(os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT))
