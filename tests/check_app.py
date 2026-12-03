#!/usr/bin/env python3
"""Check the Streamlit web UI (app.py) headlessly.

Run with the venv that has Streamlit:  .venv/bin/python tests/check_app.py

1. Every tab renders without an exception (Streamlit AppTest, no browser).
2. Each table the app shows is identical to the output of the same scout.py command
   run in the terminal with system python3 (so web and CLI cannot drift apart).
3. The comparison chart's percentiles (scout.metric_percentiles) match percentiles
   recomputed straight from the CSV here, without scout.py's helpers.
Exit 1 on any failure.
"""
import csv
import os
import subprocess
import sys

from streamlit.testing.v1 import AppTest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import scout  # noqa: E402  (only for check 3: the function under test)

A, B = "Hwang Jae-Won @ Daegu FC", "Choi Woo-Jin @ Jeonbuk Hyundai Motors FC"
DEFAULT = ["--max-age", "24"]  # app defaults: league all, age <= 24, min 600 min
failures = []


def cli(*args):
    out = subprocess.run(["python3", "scout.py", *args], cwd=ROOT, capture_output=True, text=True)
    return out.stdout.rstrip("\n")


def md_starting(at, prefix):
    hits = [m.value for m in at.markdown if m.value.startswith(prefix)]
    return hits[0] if hits else None


def check(name, ok, detail=""):
    print(f"{'OK  ' if ok else 'FAIL'} {name}" + (f" - {detail}" if detail and not ok else ""))
    if not ok:
        failures.append(name)


def app():
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=60)
    at.run()
    return at


# 1+2: ranking tab, metric mode (defaults: first metric, top 15)
at = app()
check("app renders with defaults", not at.exception, str(at.exception))
first_metric = list(scout.METRICS)[0]
check(f"rank table == CLI rank --by {first_metric}",
      md_starting(at, "## Ranking") == cli("rank", "--by", first_metric, "--top", "15", *DEFAULT))

# ranking tab, role mode
next(r for r in at.radio if r.label == "순위 기준").set_value("역할 점수").run()
check("role mode renders", not at.exception, str(at.exception))
check("role table == CLI role attacking",
      md_starting(at, "## Role score") == cli("role", "attacking", "--top", "15", *DEFAULT))

# comparison tab
at = app()
sel = [s for s in at.selectbox if s.placeholder == "이름으로 검색"]
sel[0].set_value(A)
sel[1].set_value(B)
at.run()
check("compare tab renders", not at.exception, str(at.exception))
check("compare table == CLI compare",
      md_starting(at, "## Comparison") == cli("compare", A.replace(" @ ", "@"), B.replace(" @ ", "@"), *DEFAULT))
check("chart is drawn", len(at.get("vega_lite_chart")) == 1)
check("league-mismatch warning (K2 vs K1)", any("리그가 다릅니다 (K2 vs K1)" in w.value for w in at.warning))

# comparison warnings: no league data / small sample, same league (expected from CLI `show`)
NO_DATA, SMALL = "Ahn Jae-Min @ FC Seoul", "Kim Ye-Sung @ Pohang Steelers"
show_nd, show_sm = cli("show", NO_DATA.replace(" @ ", "@")), cli("show", SMALL.replace(" @ ", "@"))
check("CLI: Ahn Jae-Min minutes unknown", "| League min | unknown |" in show_nd)
mins_sm = next(l for l in show_sm.splitlines() if l.startswith("| League min |")).split("|")[2].strip()
opts = sel[0].options
check("selectbox label shows minutes", f"{NO_DATA} (K1, 23, 분 미상)" in opts
      and any(o.startswith(f"{SMALL} (K1,") and o.endswith(f"리그 {mins_sm}분)") for o in opts))
at2 = app()
sel2 = [s for s in at2.selectbox if s.placeholder == "이름으로 검색"]
sel2[0].set_value(NO_DATA)
sel2[1].set_value(SMALL)
at2.run()
warns = [w.value for w in at2.warning]
check("no-data player renders", not at2.exception, str(at2.exception))
check("no-data warning", any(w.startswith(f"{NO_DATA}: 2026 리그 기록 없음") and "막대 없음" in w for w in warns),
      str(warns))
check("small-sample warning", any(w.startswith(f"{SMALL}: small sample (리그 {mins_sm}분") for w in warns), str(warns))
check("no league warning for same league", not any("리그가 다릅니다" in w for w in warns), str(warns))

# detail tab
at.selectbox(key="detail").set_value(A).run()
check("detail tab renders", not at.exception, str(at.exception))
check("show == CLI show", md_starting(at, f"## {A}") == cli("show", A.replace(" @ ", "@"), *DEFAULT))
check("similar == CLI similar",
      md_starting(at, f"## Similar to {A}") == cli("similar", A.replace(" @ ", "@"), "--top", "10", *DEFAULT))

# 3: chart percentiles vs independent recompute
COLS = {"passes": ("p90", "successful_passes"), "pass_acc": ("raw", "pass_acc_pct"),
        "crosses": ("p90", "successful_crosses"), "cross_acc": ("cross", "crosses_acc_pct"),
        "tackles": ("p90", "tackles"), "interceptions": ("p90", "interceptions"),
        "recoveries": ("p90", "recoveries"), "duels": ("raw", "duels_won_pct"),
        "aerial": ("raw", "aerial_duels_won_pct")}


def f(s):
    s = (s or "").strip()
    return float(s) if s else None


def val(r, k):
    kind, col = COLS[k]
    v, mins = f(r[col]), f(r["league_minutes"])
    if v is None or mins is None:
        return None
    if kind == "p90":
        return v * 90 / mins
    if kind == "cross":
        c = f(r["successful_crosses"])
        if c is None or not v or round(c * 100 / v) < 10:
            return None
    return v


with open(os.path.join(ROOT, "data", "players.csv"), encoding="utf-8", newline="") as fh:
    rows = list(csv.DictReader(fh))
players = scout.load()
for pid in (A, B):
    r = next(x for x in rows if f"{x['name']} @ {x['team']}" == pid)
    pool = [x for x in rows if x["league"] == r["league"] and f(x["league_minutes"]) is not None
            and f(x["league_minutes"]) >= 600]
    got = scout.metric_percentiles(players, next(p for p in players if p["id"] == pid))
    bad = []
    for k in COLS:
        v = val(r, k)
        vals = [x for x in (val(q, k) for q in pool) if x is not None]
        exp = None if v is None else (sum(x < v for x in vals) + 0.5 * sum(x == v for x in vals)) * 100 / len(vals)
        if (exp is None) != (got[k] is None) or (exp is not None and abs(exp - got[k]) > 1e-9):
            bad.append(f"{k}: CSV {exp} vs scout {got[k]}")
    check(f"chart percentiles {pid} (9 metrics)", not bad, "; ".join(bad))

print(f"\n{'PASS' if not failures else 'FAIL'} - {len(failures)} failures")
sys.exit(1 if failures else 0)
