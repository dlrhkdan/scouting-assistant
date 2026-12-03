#!/usr/bin/env python3
"""Check scout.py's stat grades against grades recomputed straight from the CSV.

Does not import scout.py: per-90 values, percentiles and grades are re-done here
independently, then `scout.py grades` is run for every graded player (600+ league min)
and its printed grade and percentile are compared.

Rules re-implemented here (from CLAUDE.md / the agreed plan):
- pool: same league, league_minutes >= 600
- metric percentile: (below + 0.5 * equal) / n * 100 within the pool
- cross accuracy is used only with >= 10 cross attempts (successful * 100 / pct, rounded)
- attribute percentile: mean of its metrics' percentiles
- grade: 1 + floor(percentile / 10), max 10

Run: python3 tests/check_grades.py   (exit 1 on any mismatch)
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
ATTRS = {
    "buildup": [("p90", "successful_passes"), ("pct", "pass_acc_pct")],
    "defending": [("p90", "tackles"), ("p90", "interceptions"), ("p90", "recoveries")],
    "crossing": [("p90", "successful_crosses"), ("cross", "crosses_acc_pct")],
}


def f(s):
    s = (s or "").strip()
    return float(s) if s else None


def value(r, kind, col):
    v = f(r[col])
    if v is None:
        return None
    if kind == "p90":
        return v * 90 / f(r["league_minutes"])
    if kind == "cross":
        count = f(r["successful_crosses"])
        if count is None or not v or round(count * 100 / v) < MIN_ATTEMPTS:
            return None
    return v


def expected():
    with open(CSV_PATH, encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.DictReader(fh)
                if f(r["league_minutes"]) is not None and f(r["league_minutes"]) >= POOL_MIN]
    out = {}
    for r in rows:
        pool = [q for q in rows if q["league"] == r["league"]]
        res = {}
        for attr, metrics in ATTRS.items():
            pcts = []
            for kind, col in metrics:
                v = value(r, kind, col)
                if v is None:
                    continue
                vals = [x for x in (value(q, kind, col) for q in pool) if x is not None]
                below = sum(1 for x in vals if x < v)
                equal = sum(1 for x in vals if x == v)
                pcts.append((below + 0.5 * equal) * 100 / len(vals))
            if pcts:
                pct = sum(pcts) / len(pcts)
                res[attr] = (str(min(10, 1 + int(pct // 10))), f"{pct:.1f}")
            else:
                res[attr] = ("-", "-")
        out[f"{r['name']} @ {r['team']} ({LEAGUES[r['league']]})"] = res
    return out


def from_scout(names):
    cmd = ["python3", "scout.py", "grades"] + [n.rsplit(" (", 1)[0].replace(" @ ", "@") for n in names]
    out = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if out.returncode != 0:
        print(out.stderr)
        sys.exit(1)
    got, cur = {}, None
    for line in out.stdout.splitlines():
        m = re.match(r"^### (.+)$", line)
        if m:
            cur = m.group(1)
            got[cur] = {}
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if cur and len(cells) == 5 and cells[0] in ATTRS:
            got[cur][cells[0]] = (cells[1], cells[2])
    return got


def main():
    exp = expected()
    got = from_scout(list(exp))
    bad = 0
    for name, attrs in exp.items():
        for attr, e in attrs.items():
            g = got.get(name, {}).get(attr)
            if g != e:
                bad += 1
                print(f"MISMATCH {name} {attr}: CSV grade/pct {e} vs scout.py {g}")
    total = len(exp) * len(ATTRS)
    by_lg = {lg: sum(1 for n in exp if n.endswith(f"({lg})")) for lg in ("K1", "K2")}
    print(f"Players graded: {len(exp)} (K1 {by_lg['K1']}, K2 {by_lg['K2']}); "
          f"checked {total} grades: {total - bad}/{total} match - {'PASS' if not bad else 'FAIL'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
