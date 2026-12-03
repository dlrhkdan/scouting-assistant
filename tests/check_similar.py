#!/usr/bin/env python3
"""Check scout.py's `similar` output against distances recomputed straight from the CSV.

Does not import scout.py. Rules re-implemented here (from CLAUDE.md / the agreed plan):
- metrics: passes/90, pass acc, crosses/90, cross acc (only with >= 10 attempts),
  tackles/90, interceptions/90, recoveries/90, duels won %, aerial duels won %
- z-score within the player's own league; mean and population sd over that league's
  players with >= 600 league minutes
- distance = sqrt(mean of squared z differences) over metrics both players have;
  candidates need >= 7 shared metrics
- candidates: 600+ league minutes, target excluded, ranked per league, ties by name
Compares the full candidate lists (`--top 0`). Also checks, on scout.py's own output, that
the target never appears in its own list and that distance(A, B) == distance(B, A) for
same-league targets.

Run: python3 tests/check_similar.py   (exit 1 on any mismatch)
"""
import csv
import math
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(ROOT, "data", "players.csv")
POOL_MIN, MIN_ATTEMPTS, MIN_COMMON = 600, 10, 7
LEAGUES = {"K League 1": "K1", "K League 2": "K2"}
METRICS = [("p90", "successful_passes"), ("raw", "pass_acc_pct"), ("p90", "successful_crosses"),
           ("cross", "crosses_acc_pct"), ("p90", "tackles"), ("p90", "interceptions"),
           ("p90", "recoveries"), ("raw", "duels_won_pct"), ("raw", "aerial_duels_won_pct")]
TARGETS = ["Hwang Jae-Won@Daegu FC", "Lee Sang-Min@Suwon Samsung Bluewings",
           "Choi Woo-Jin@Jeonbuk Hyundai Motors FC", "Kim Jae-Hyun@FC Anyang"]


def f(s):
    s = (s or "").strip()
    return float(s) if s else None


def value(r, kind, col):
    v = f(r[col])
    mins = f(r["league_minutes"])
    if v is None or mins is None:
        return None
    if kind == "p90":
        return v * 90 / mins
    if kind == "cross":
        count = f(r["successful_crosses"])
        if count is None or not v or round(count * 100 / v) < MIN_ATTEMPTS:
            return None
    return v


def load():
    with open(CSV_PATH, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["id"] = f"{r['name']} @ {r['team']}"
        r["lg"] = LEAGUES[r["league"]]
    pool = [r for r in rows if f(r["league_minutes"]) is not None and f(r["league_minutes"]) >= POOL_MIN]
    stats = {}
    for lg in ("K1", "K2"):
        for kind, col in METRICS:
            vals = [x for x in (value(r, kind, col) for r in pool if r["lg"] == lg) if x is not None]
            mean = sum(vals) / len(vals)
            sd = math.sqrt(sum((x - mean) ** 2 for x in vals) / len(vals))
            stats[(lg, col)] = (mean, sd)
    return rows, pool, stats


def z(r, kind, col, stats):
    v = value(r, kind, col)
    if v is None:
        return None
    mean, sd = stats[(r["lg"], col)]
    return (v - mean) / sd


def distance(a, b, stats):
    d = []
    for kind, col in METRICS:
        za, zb = z(a, kind, col, stats), z(b, kind, col, stats)
        if za is not None and zb is not None:
            d.append(zb - za)
    if len(d) < MIN_COMMON:
        return None
    return math.sqrt(sum(x * x for x in d) / len(d))


def scout_lists(query):
    out = subprocess.run(["python3", "scout.py", "similar", query, "--top", "0"], cwd=ROOT, capture_output=True, text=True)
    if out.returncode != 0:
        print(out.stderr)
        sys.exit(1)
    got, lg = {}, None
    for line in out.stdout.splitlines():
        m = re.match(r"^### Candidates in (K1|K2)$", line)
        if m:
            lg = m.group(1)
            got[lg] = []
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if lg and len(cells) == 11 and cells[0].isdigit():
            got[lg].append((cells[1], cells[7]))
    return got


def main():
    rows, pool, stats = load()
    by_id = {r["id"]: r for r in rows}
    bad = checked = 0
    outputs = {}
    for t in TARGETS:
        target = by_id[t.replace("@", " @ ")]
        got = outputs[target["id"]] = scout_lists(t)
        for lg in ("K1", "K2"):
            cands = [(distance(target, r, stats), r["id"]) for r in pool if r["lg"] == lg and r["id"] != target["id"]]
            exp = [(rid, f"{d:.2f}") for d, rid in sorted((d, rid) for d, rid in cands if d is not None)]
            checked += 1
            same = got.get(lg) == exp
            if not same:
                bad += 1
                print(f"MISMATCH {target['id']} -> {lg}\n  CSV:      {exp[:5]}...\n  scout.py: {got.get(lg, [])[:5]}...")
            if any(name == target["id"] for name, _ in got.get(lg, [])):
                bad += 1
                print(f"SELF IN LIST {target['id']} ({lg})")
            print(f"{target['id']} -> {lg}: {len(exp)} candidates " + ("OK" if same else "DIFF")
                  + (f" (1st: {exp[0][0]} {exp[0][1]})" if exp else ""))
    ids = list(outputs)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if by_id[a]["lg"] != by_id[b]["lg"]:
                continue
            lg = by_id[a]["lg"]
            dab = dict(outputs[a].get(lg, [])).get(b)
            dba = dict(outputs[b].get(lg, [])).get(a)
            checked += 1
            if dab is None or dab != dba:
                bad += 1
            print(f"Symmetry {a} <-> {b}: {dab} vs {dba} " + ("OK" if dab is not None and dab == dba else "DIFF"))
    print(f"Checks: {checked}, mismatches: {bad} - {'PASS' if bad == 0 else 'FAIL'}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
