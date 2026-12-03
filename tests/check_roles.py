#!/usr/bin/env python3
"""Check scout.py's role scores against scores recomputed straight from the CSV.

Does not import scout.py. Rules re-implemented here (from CLAUDE.md / the agreed plan):
- weights (user-chosen draft, 2026-12-03):
    attacking: crosses/90 25, G+A/90 20, passes/90 20, cross acc 15, pass acc 10, recoveries/90 10
    defensive: tackles/90 25, interceptions/90 25, duels % 20, aerial % 15, recoveries/90 15
    buildup:   passes/90 35, pass acc 35, recoveries/90 15, interceptions/90 15
- metric percentile: (below + 0.5 * equal) / n * 100 within the same league, 600+ league min
- cross accuracy only with >= 10 cross attempts (successful * 100 / pct, rounded)
- score = weighted mean of available percentiles; missing metric -> weights renormalised, "partial"
- listed: 600+ league minutes, per league, sorted by score (ties by name)

Compares every row (rank order, score, each metric percentile, partial flag) for all
3 roles x 2 leagues.

Run: python3 tests/check_roles.py   (exit 1 on any mismatch)
"""
import csv
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(ROOT, "data", "players.csv")
POOL_MIN, MIN_ATTEMPTS = 600, 10
LEAGUES = {"K League 1": "K1", "K League 2": "K2"}
M = {  # metric key -> (kind, columns)
    "crosses": ("p90", ["successful_crosses"]), "ga": ("p90", ["goals", "assists"]),
    "passes": ("p90", ["successful_passes"]), "cross_acc": ("cross", ["crosses_acc_pct"]),
    "pass_acc": ("raw", ["pass_acc_pct"]), "recoveries": ("p90", ["recoveries"]),
    "tackles": ("p90", ["tackles"]), "interceptions": ("p90", ["interceptions"]),
    "duels": ("raw", ["duels_won_pct"]), "aerial": ("raw", ["aerial_duels_won_pct"]),
}
ROLES = {
    "attacking": [("crosses", 25), ("ga", 20), ("passes", 20), ("cross_acc", 15), ("pass_acc", 10), ("recoveries", 10)],
    "defensive": [("tackles", 25), ("interceptions", 25), ("duels", 20), ("aerial", 15), ("recoveries", 15)],
    "buildup": [("passes", 35), ("pass_acc", 35), ("recoveries", 15), ("interceptions", 15)],
}


def f(s):
    s = (s or "").strip()
    return float(s) if s else None


def value(r, key):
    kind, cols = M[key]
    vals = [f(r[c]) for c in cols]
    if any(v is None for v in vals):
        return None
    if kind == "p90":
        return sum(vals) * 90 / f(r["league_minutes"])
    if kind == "cross":
        count = f(r["successful_crosses"])
        if count is None or not vals[0] or round(count * 100 / vals[0]) < MIN_ATTEMPTS:
            return None
    return vals[0]


def expected(role, pool):
    out = {}
    for lg in ("K1", "K2"):
        group = [r for r in pool if r["lg"] == lg]
        rows = []
        for r in group:
            total = wsum = 0
            parts = []
            for key, w in ROLES[role]:
                v = value(r, key)
                vals = [x for x in (value(q, key) for q in group) if x is not None]
                if v is None:
                    parts.append("-")
                    continue
                below = sum(1 for x in vals if x < v)
                equal = sum(1 for x in vals if x == v)
                pct = (below + 0.5 * equal) * 100 / len(vals)
                parts.append(f"{pct:.1f}")
                total += w * pct
                wsum += w
            if wsum:
                rows.append((total / wsum, r["id"], parts, "-" in parts))
        rows.sort(key=lambda x: (-x[0], x[1]))
        out[lg] = [(rid, f"{sc:.1f}", parts, partial) for sc, rid, parts, partial in rows]
    return out


def from_scout(role):
    out = subprocess.run(["python3", "scout.py", "role", role], cwd=ROOT, capture_output=True, text=True)
    if out.returncode != 0:
        print(out.stderr)
        sys.exit(1)
    got, lg = {}, None
    n = len(ROLES[role])
    for line in out.stdout.splitlines():
        m = re.match(r"^### (K1|K2)$", line)
        if m:
            lg = m.group(1)
            got[lg] = []
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if lg and len(cells) == 9 + n and cells[0].isdigit():
            got[lg].append((cells[1], cells[7], cells[8:8 + n], "partial" in cells[-1]))
    return got


def main():
    with open(CSV_PATH, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    pool = []
    for r in rows:
        if f(r["league_minutes"]) is not None and f(r["league_minutes"]) >= POOL_MIN:
            r["id"], r["lg"] = f"{r['name']} @ {r['team']}", LEAGUES[r["league"]]
            pool.append(r)
    bad = 0
    for role in ROLES:
        exp, got = expected(role, pool), from_scout(role)
        for lg in ("K1", "K2"):
            e, g = exp[lg], got.get(lg, [])
            ok = e == g
            if not ok:
                bad += 1
                for i, (a, b) in enumerate(zip(e, g), 1):
                    if a != b:
                        print(f"  first diff at #{i}: CSV {a} vs scout.py {b}")
                        break
                if len(e) != len(g):
                    print(f"  row count: CSV {len(e)} vs scout.py {len(g)}")
            partial = sum(1 for x in e if x[3])
            print(f"{role} {lg}: {len(e)} rows " + ("OK" if ok else "DIFF")
                  + (f" (1st: {e[0][0]} {e[0][1]}; partial rows: {partial})" if e else ""))
    print(f"Tables checked: {len(ROLES) * 2}, mismatches: {bad} - {'PASS' if not bad else 'FAIL'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
