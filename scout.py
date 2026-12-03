#!/usr/bin/env python3
"""Scouting assistant for K League 1 and 2 full-backs (U24 focus).

Every number shown to the user comes from this script. Standard library only.

    python3 scout.py list [filters]
    python3 scout.py rank --by tackles [filters] [--top N] [--combine]
    python3 scout.py compare "Name@Team" "Name@Team" ...
    python3 scout.py show "Name@Team"
    python3 scout.py grades "Name@Team" ...
    python3 scout.py similar "Name@Team" [--top N] [filters]
    python3 scout.py role attacking|defensive|buildup [--top N] [filters]
    python3 scout.py rate "Name@Team" --defending 7 [--speed N ...]
    python3 scout.py note "Name@Team" "text"
"""
import argparse
import csv
import datetime
import os
import math
import re
import statistics
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data", "players.csv")
WATCHLIST = os.path.join(ROOT, "watchlist")
REPORTS = os.path.join(ROOT, "reports")

FB_ROLES = {"LB", "RB", "LWB", "RWB"}
LOW_MINUTES = 900  # still ranked, but flagged "low minutes"
LEAGUES = {"K League 1": "K1", "K League 2": "K2"}

# key: (label, kind, columns, count column for pct)
# kind: "raw" = value as is, "p90" = sum of columns per 90 league minutes, "pct" = percentage
METRICS = {
    "rating": ("Avg rating", "raw", ["avg_rating"], None),
    "tackles": ("Tackles /90", "p90", ["tackles"], None),
    "interceptions": ("Interceptions /90", "p90", ["interceptions"], None),
    "recoveries": ("Recoveries /90", "p90", ["recoveries"], None),
    "passes": ("Successful passes /90", "p90", ["successful_passes"], None),
    "crosses": ("Successful crosses /90", "p90", ["successful_crosses"], None),
    "ga": ("Goals+assists /90", "p90", ["goals", "assists"], None),
    "pass_acc": ("Pass accuracy", "pct", ["pass_acc_pct"], "successful_passes"),
    "cross_acc": ("Cross accuracy", "pct", ["crosses_acc_pct"], "successful_crosses"),
    "duels": ("Duels won (overall)", "pct", ["duels_won_pct"], None),
    "ground_duels": ("Ground duels won", "pct", ["ground_duels_won_pct"], None),
    "aerial": ("Aerial duels won", "pct", ["aerial_duels_won_pct"], None),
}

# User's own ratings (1-10), stored in rating_<attr> columns, entered only via `rate`.
RATING_ATTRS = ["speed", "buildup", "defending", "crossing", "stamina"]

# Stat grades: league percentile of each metric, averaged per attribute, mapped to 1-10.
# Pool = same league, league minutes >= GRADE_POOL_MIN (fixed; filters do not change it).
# speed and stamina have no source data, so they get no stat grade.
GRADE_ATTRS = {
    "buildup": ["passes", "pass_acc"],
    "defending": ["tackles", "interceptions", "recoveries"],
    "crossing": ["crosses", "cross_acc"],
}
GRADE_POOL_MIN = 600
MIN_CROSS_ATTEMPTS = 10  # below this, cross accuracy is left out of the crossing grade

# Similar players: z-scores within each player's own league (pool = GRADE_POOL_MIN+ min),
# distance = root mean square of z differences over metrics both players have.
SIMILAR_METRICS = ["passes", "pass_acc", "crosses", "cross_acc", "tackles", "interceptions",
                   "recoveries", "duels", "aerial"]
SIMILAR_MIN_COMMON = 7

# Role scores (user-chosen weights, edit here): weighted mean of league percentiles
# (same pool and percentile rule as stat grades). Missing metrics -> weights renormalised,
# row flagged "partial".
ROLES = {
    "attacking": {"crosses": 25, "ga": 20, "passes": 20, "cross_acc": 15, "pass_acc": 10, "recoveries": 10},
    "defensive": {"tackles": 25, "interceptions": 25, "duels": 20, "aerial": 15, "recoveries": 15},
    "buildup": {"passes": 35, "pass_acc": 35, "recoveries": 15, "interceptions": 15},
}


def die(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


def num(s):
    s = (s or "").strip()
    return float(s) if s else None


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def load():
    players = []
    with open(DATA, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            roles = [r.strip() for r in row["position"].split("/") if r.strip()]
            minutes = num(row["league_minutes"])
            row.update(
                id=f"{row['name']} @ {row['team']}",
                lg=LEAGUES.get(row["league"], row["league"]),
                roles=roles,
                primary=roles[0] if roles else "",
                converted=not roles or roles[0] not in FB_ROLES,
                minutes=int(minutes) if minutes is not None else None,
            )
            players.append(row)
    return players


def is_small(p, min_minutes):
    return p["minutes"] is None or p["minutes"] < min_minutes


def sample_flag(p, min_minutes):
    if p["minutes"] is None:
        return "small sample (league minutes unknown)"
    if p["minutes"] < min_minutes:
        return "small sample"
    if p["minutes"] < LOW_MINUTES:
        return f"low minutes (<{LOW_MINUTES})"
    return ""


def kind_label(p):
    return f"converted ({p['primary']})" if p["converted"] else "specialist"


def apply_filters(players, args):
    out = []
    for p in players:
        if args.league != "all" and p["lg"] != args.league:
            continue
        if args.specialists and p["converted"]:
            continue
        if args.side and not any(r in FB_ROLES and r.startswith(args.side) for r in p["roles"]):
            continue
        if args.max_age is not None and (num(p["age"]) is None or num(p["age"]) > args.max_age):
            continue
        out.append(p)
    return out


def metric_value(p, key):
    """Metric value from league stats, or None. Rows without league minutes have
    stats from other competitions, so they never get a value."""
    _, kind, cols, _ = METRICS[key]
    if p["minutes"] is None:
        return None
    vals = [num(p[c]) for c in cols]
    if any(v is None for v in vals):
        return None
    if kind == "p90":
        return sum(vals) * 90 / p["minutes"] if p["minutes"] > 0 else None
    return vals[0]


def fmt_metric(p, key):
    v = metric_value(p, key)
    if v is None:
        return "-"
    _, kind, _, count_col = METRICS[key]
    if kind != "pct":
        return f"{v:.2f}"
    s = f"{v:.1f}%"
    count = num(p[count_col]) if count_col else None
    if count is not None and v > 0:
        s += f" ({int(count)}/{round(count * 100 / v)})"
    return s


def cross_attempts(p):
    """Cross attempts implied by successful crosses and cross accuracy, or None."""
    count, pct = num(p["successful_crosses"]), num(p["crosses_acc_pct"])
    if count is None or not pct:
        return None
    return round(count * 100 / pct)


def grade_value(p, key):
    """Metric value used for grading, or None if it must be left out."""
    if key == "cross_acc":
        attempts = cross_attempts(p)
        if attempts is None or attempts < MIN_CROSS_ATTEMPTS:
            return None
    return metric_value(p, key)


def grade_pool(players, lg):
    return [p for p in players if p["lg"] == lg and p["minutes"] is not None
            and p["minutes"] >= GRADE_POOL_MIN]


def percentile(v, values):
    """Share of values below v, ties counted half, in percent (v is one of values)."""
    below = sum(1 for x in values if x < v)
    equal = sum(1 for x in values if x == v)
    return (below + 0.5 * equal) * 100 / len(values)


def stat_grades(players, p):
    """{attr: (grade, attr percentile, [(metric, value, percentile)], skipped)} or None
    if the player is outside the grading pool."""
    if p["minutes"] is None or p["minutes"] < GRADE_POOL_MIN:
        return None
    pool = grade_pool(players, p["lg"])
    out = {}
    for attr, keys in GRADE_ATTRS.items():
        parts, skipped = [], []
        for k in keys:
            v = grade_value(p, k)
            if v is None:
                skipped.append(k)
                continue
            values = [x for x in (grade_value(q, k) for q in pool) if x is not None]
            parts.append((k, v, percentile(v, values), len(values)))
        if parts:
            pct = sum(x[2] for x in parts) / len(parts)
            out[attr] = (min(10, 1 + int(pct // 10)), pct, parts, skipped)
        else:
            out[attr] = (None, None, [], skipped)
    return out


def league_zstats(players):
    """{(league, metric): (mean, population sd)} over each league's grading pool."""
    out = {}
    for lg in ("K1", "K2"):
        pool = grade_pool(players, lg)
        for k in SIMILAR_METRICS:
            vals = [v for v in (grade_value(q, k) for q in pool) if v is not None]
            if len(vals) >= 2 and statistics.pstdev(vals) > 0:
                out[(lg, k)] = (statistics.fmean(vals), statistics.pstdev(vals))
    return out


def zscore(p, k, zs):
    v = grade_value(p, k)
    st = zs.get((p["lg"], k))
    if v is None or st is None:
        return None
    return (v - st[0]) / st[1]


def similarity(a, b, zs):
    """(rms distance, [(metric, z diff)]) over common metrics, or None if too few."""
    diffs = []
    for k in SIMILAR_METRICS:
        za, zb = zscore(a, k, zs), zscore(b, k, zs)
        if za is not None and zb is not None:
            diffs.append((k, zb - za))
    if len(diffs) < SIMILAR_MIN_COMMON:
        return None
    return math.sqrt(sum(d * d for _, d in diffs) / len(diffs)), diffs


def pool_values(players):
    """{(league, metric): [values]} over each league's grading pool."""
    keys = {k for w in ROLES.values() for k in w}
    out = {}
    for lg in ("K1", "K2"):
        pool = grade_pool(players, lg)
        for k in keys:
            out[(lg, k)] = [v for v in (grade_value(q, k) for q in pool) if v is not None]
    return out


def role_score(p, role, pv):
    """(score 0-100 or None, {metric: percentile or None}, partial)."""
    parts, total, wsum = {}, 0.0, 0
    for k, w in ROLES[role].items():
        v = grade_value(p, k)
        vals = pv[(p["lg"], k)]
        if v is None or not vals:
            parts[k] = None
            continue
        parts[k] = percentile(v, vals)
        total += w * parts[k]
        wsum += w
    if not wsum:
        return None, parts, True
    return total / wsum, parts, any(x is None for x in parts.values())


def metric_percentiles(players, p, keys=None):
    """{metric: league percentile or None} for p against its league's grading pool
    (same rule as stat grades). Used by the web UI's comparison chart."""
    out = {}
    pool = grade_pool(players, p["lg"])
    for k in keys or SIMILAR_METRICS:
        v = grade_value(p, k)
        vals = [x for x in (grade_value(q, k) for q in pool) if x is not None]
        out[k] = percentile(v, vals) if v is not None and vals else None
    return out


def fmt_rating(p, attr):
    return p["rating_" + attr].strip() or "-"


def grade_section(players, p):
    """Markdown lines: stat grades (computed) next to the user's own ratings."""
    lines = []
    g = stat_grades(players, p)
    if g is None:
        lines.append(f"Stat grades: none — {sample_flag(p, GRADE_POOL_MIN)} "
                     f"({fmt_minutes(p)} league min; grading needs {GRADE_POOL_MIN}+).")
        lines.append("")
    else:
        n = len(grade_pool(players, p["lg"]))
        lines.append(f"Stat grade pool: {p['lg']} full-backs with {GRADE_POOL_MIN}+ league min (n={n}).")
        flag = sample_flag(p, GRADE_POOL_MIN)
        if flag:
            lines.append(f"Note: {flag} ({fmt_minutes(p)} league min).")
        lines.append("")
    rows = []
    for attr in RATING_ATTRS:
        if attr not in GRADE_ATTRS:
            rows.append([attr, "no data", "-", "-", fmt_rating(p, attr)])
            continue
        if g is None:
            rows.append([attr, "-", "-", "-", fmt_rating(p, attr)])
            continue
        grade, pct, parts, skipped = g[attr]
        detail = ", ".join(f"{METRICS[k][0]} {fmt_metric(p, k)} → p{x:.1f} (n={m})" for k, _, x, m in parts)
        if "cross_acc" in skipped and metric_value(p, "cross_acc") is not None:
            detail += f"; cross accuracy left out ({cross_attempts(p)} attempts < {MIN_CROSS_ATTEMPTS})"
        elif skipped:
            detail += ("; " if detail else "") + "no data: " + ", ".join(METRICS[k][0] for k in skipped)
        rows.append([attr, grade if grade is not None else "-", f"{pct:.1f}" if pct is not None else "-",
                     detail, fmt_rating(p, attr)])
    lines += table(["Attribute", "Stat grade (1-10)", "Percentile", "Based on", "My rating"], rows)
    return lines


def fmt_value(p):
    v = num(p["market_value_eur"])
    if v is None:
        return "-"
    return f"€{v / 1e6:.2f}M" if v >= 1e6 else f"€{v / 1e3:.0f}K"


def fmt_minutes(p):
    return "unknown" if p["minutes"] is None else str(p["minutes"])


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return lines


def filter_desc(args):
    parts = [f"league={args.league}", f"min minutes={args.min_minutes}"]
    parts.append("specialists only" if args.specialists else "incl. converted")
    if args.side:
        parts.append(f"side={args.side}")
    if args.max_age is not None:
        parts.append(f"max age={args.max_age}")
    if args.include_small:
        parts.append("small samples included")
    return ", ".join(parts)


def resolve(players, query):
    """Find one player from 'Name@Team' or 'Name' (partial, case-insensitive)."""
    name_q, _, team_q = query.partition("@")
    name_q, team_q = norm(name_q), norm(team_q)
    hits = [p for p in players if name_q in norm(p["name"]) and team_q in norm(p["team"])]
    if len(hits) > 1:
        exact = [p for p in hits if norm(p["name"]) == name_q]
        if len(exact) == 1:
            hits = exact
    if not hits:
        die(f"No player matches '{query}'.")
    if len(hits) > 1:
        die(f"'{query}' is ambiguous; use Name@Team:\n" + "\n".join(f"  {p['id']} ({p['lg']})" for p in hits))
    return hits[0]


def cmd_list(players, args):
    ps = apply_filters(players, args)
    ps.sort(key=lambda p: (p["lg"], -(p["minutes"] or -1)))
    lines = [f"## Player list ({filter_desc(args)})", ""]
    for lg in ("K1", "K2"):
        group = [p for p in ps if p["lg"] == lg]
        if not group:
            continue
        rows = [[p["id"], p["lg"], p["position"], kind_label(p), p["age"], fmt_minutes(p),
                 fmt_value(p), sample_flag(p, args.min_minutes)] for p in group]
        lines += [f"### {lg} ({len(group)} players)", ""]
        lines += table(["Player", "Lg", "Pos", "Type", "Age", "League min", "Value", "Flag"], rows)
        lines.append("")
    return lines, f"list_{args.league}"


def cmd_rank(players, args):
    label = METRICS[args.by][0]
    ps = apply_filters(players, args)
    groups = [("K1+K2", ps)] if args.combine else [(lg, [p for p in ps if p["lg"] == lg]) for lg in ("K1", "K2")]
    lines = [f"## Ranking: {label} ({filter_desc(args)})", ""]
    if args.combine:
        lines += ["> K League 1 and K League 2 combined on request; league levels differ.", ""]
    for name, group in groups:
        if not group:
            continue
        small = [p for p in group if is_small(p, args.min_minutes)]
        pool = group if args.include_small else [p for p in group if not is_small(p, args.min_minutes)]
        ranked = [p for p in pool if metric_value(p, args.by) is not None]
        no_data = [p for p in pool if metric_value(p, args.by) is None]
        ranked.sort(key=lambda p: metric_value(p, args.by), reverse=True)
        if args.top:
            ranked = ranked[:args.top]
        rows = [[i, p["id"], p["lg"], p["position"], kind_label(p), fmt_minutes(p),
                 fmt_metric(p, args.by), sample_flag(p, args.min_minutes)]
                for i, p in enumerate(ranked, 1)]
        lines += [f"### {name}", ""]
        lines += table(["#", "Player", "Lg", "Pos", "Type", "League min", label, "Flag"], rows)
        if small and not args.include_small:
            lines += ["", f"Excluded as small sample (<{args.min_minutes} min): " + ", ".join(p["id"] for p in small)]
        if no_data:
            lines += ["", "No data for this metric: " + ", ".join(p["id"] for p in no_data)]
        lines.append("")
    return lines, f"rank_{args.by}_{args.league}"


def cmd_compare(players, args):
    ps = [resolve(players, q) for q in args.players]
    if len({p["id"] for p in ps}) < len(ps):
        die("The same player was given twice.")
    rows = [
        ["League"] + [p["league"] for p in ps],
        ["Position"] + [p["position"] for p in ps],
        ["Type"] + [kind_label(p) for p in ps],
        ["Age"] + [p["age"] or "-" for p in ps],
        ["Foot"] + [p["foot"] or "-" for p in ps],
        ["Height"] + [p["height_cm"] or "-" for p in ps],
        ["Value"] + [fmt_value(p) for p in ps],
        ["Apps / starts"] + [f"{p['league_apps'] or '-'} / {p['league_starts'] or '-'}" for p in ps],
        ["League min"] + [fmt_minutes(p) for p in ps],
        ["Sample"] + [sample_flag(p, args.min_minutes) or "ok" for p in ps],
    ]
    rows += [[METRICS[k][0]] + [fmt_metric(p, k) for p in ps] for k in METRICS]
    lines = [f"## Comparison (min minutes={args.min_minutes})", ""]
    lines += table(["", *[p["id"] for p in ps]], rows)
    warnings = []
    if len({p["lg"] for p in ps}) > 1:
        warnings.append("Players are from different leagues (K1 vs K2); numbers are not like-for-like.")
    duel_types = {("overall" if metric_value(p, "duels") is not None else
                   "ground" if metric_value(p, "ground_duels") is not None else None) for p in ps} - {None}
    if len(duel_types) > 1:
        warnings.append("Duel % types differ (overall vs ground-only); do not compare those rows.")
    for p in ps:
        if is_small(p, args.min_minutes):
            warnings.append(f"{p['id']}: {sample_flag(p, args.min_minutes)} ({fmt_minutes(p)} league min).")
    if warnings:
        lines += ["", "**Warnings**", ""] + [f"- {w}" for w in warnings]
    lines += ["", "**Data notes**", ""] + [f"- {p['id']}: {p['notes'] or '-'}" for p in ps]
    return lines, "compare_" + "_vs_".join(slug(p["name"]) for p in ps)[:80]


def watchlist_path(p):
    return os.path.join(WATCHLIST, f"{slug(p['name'])}__{slug(p['team'])}.md")


def cmd_show(players, args):
    p = resolve(players, args.player)
    lines = [f"## {p['id']} ({p['lg']})", ""]
    info = [
        ["League", p["league"]], ["Position", f"{p['position']} — {kind_label(p)}"],
        ["Born", f"{p['birth_date']} (age {p['age']})"], ["Foot", p["foot"] or "-"],
        ["Height", p["height_cm"] or "-"], ["Value", fmt_value(p)],
        ["Apps / starts", f"{p['league_apps'] or '-'} / {p['league_starts'] or '-'}"],
        ["League min", fmt_minutes(p)], ["All-comps min", p["all_minutes"] or "-"],
        ["Goals / assists", f"{p['goals'] or '-'} / {p['assists'] or '-'}"],
        ["Sample", sample_flag(p, args.min_minutes) or "ok"],
    ]
    info += [[METRICS[k][0], fmt_metric(p, k)] for k in METRICS]
    info += [["Source", f"{p['source']} (as of {p['as_of_date']})"], ["Data notes", p["notes"] or "-"]]
    lines += table(["Field", "Value"], info)
    lines += ["", "### Stat grades (scout.py) and my ratings", ""] + grade_section(players, p)
    path = watchlist_path(p)
    lines += ["", "### Watchlist notes", ""]
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            lines += [l.rstrip("\n") for l in f if not l.startswith("# ")]
    else:
        lines.append("(none)")
    return lines, f"show_{slug(p['name'])}_{slug(p['team'])}"


def cmd_grades(players, args):
    ps = [resolve(players, q) for q in args.players]
    lines = ["## Stat grades (computed by scout.py) and my ratings", "",
             f"Grade = 1 + floor(attribute percentile / 10), max 10. Attribute percentile = mean of its "
             f"metrics' league percentiles (ties count half). Pool is fixed: same league, "
             f"{GRADE_POOL_MIN}+ league min; filters do not change it.", ""]
    for p in ps:
        lines += [f"### {p['id']} ({p['lg']})", ""] + grade_section(players, p) + [""]
    return lines, "grades_" + "_".join(slug(p["name"]) for p in ps)[:80]


def cmd_similar(players, args):
    target = resolve(players, args.player)
    zs = league_zstats(players)
    lines = [f"## Similar to {target['id']} ({target['lg']}) ({filter_desc(args)})", "",
             f"> Statistical profile similarity, not a judgement of level. Each player's metrics are "
             f"z-scores within their own league (pool: {GRADE_POOL_MIN}+ league min), so K1 and K2 "
             f"players are compared by relative profile; league strength is not adjusted. "
             f"Distance = root mean square of z differences over shared metrics "
             f"(min {SIMILAR_MIN_COMMON} of {len(SIMILAR_METRICS)}); smaller = more similar.", ""]
    if is_small(target, GRADE_POOL_MIN):
        lines += [f"**Warning:** {target['id']} is {sample_flag(target, GRADE_POOL_MIN)} "
                  f"({fmt_minutes(target)} league min); the profile is unreliable.", ""]
    prof = []
    for k in SIMILAR_METRICS:
        z = zscore(target, k, zs)
        prof.append([METRICS[k][0], fmt_metric(target, k), "-" if z is None else f"{z:+.2f}"])
    lines += [f"### Profile: {target['id']} ({target['lg']})", ""]
    lines += table(["Metric", "Value", f"z ({target['lg']})"], prof)
    lines.append("")
    if target["minutes"] is not None and "cross_acc" in SIMILAR_METRICS and grade_value(target, "cross_acc") is None \
            and metric_value(target, "cross_acc") is not None:
        lines += [f"Cross accuracy left out ({cross_attempts(target)} attempts < {MIN_CROSS_ATTEMPTS}).", ""]
    cands = [p for p in apply_filters(players, args) if p["id"] != target["id"]]
    for lg in ("K1", "K2"):
        group = [p for p in cands if p["lg"] == lg]
        if not group:
            continue
        small = [p for p in group if is_small(p, args.min_minutes)]
        pool = group if args.include_small else [p for p in group if not is_small(p, args.min_minutes)]
        scored, too_few = [], []
        for p in pool:
            r = similarity(target, p, zs)
            (too_few.append(p) if r is None else scored.append((r[0], p, r[1])))
        scored.sort(key=lambda x: (x[0], x[1]["id"]))
        if args.top:
            scored = scored[:args.top]
        rows = []
        for i, (dist, p, diffs) in enumerate(scored, 1):
            by_gap = sorted(diffs, key=lambda x: abs(x[1]))
            close = ", ".join(k for k, _ in by_gap[:2])
            far = ", ".join(f"{k} {d:+.2f}" for k, d in by_gap[::-1][:2])
            rows.append([i, p["id"], p["lg"], p["position"], kind_label(p), p["age"], fmt_minutes(p),
                         f"{dist:.2f}", close, far, sample_flag(p, args.min_minutes)])
        lines += [f"### Candidates in {lg}", ""]
        lines += table(["#", "Player", "Lg", "Pos", "Type", "Age", "League min", "Distance",
                        "Closest", "Most different (z vs target)", "Flag"], rows)
        if small and not args.include_small:
            lines += ["", f"Excluded as small sample (<{args.min_minutes} min): {len(small)} players"]
        if too_few:
            lines += ["", f"Too few shared metrics (<{SIMILAR_MIN_COMMON}): " + ", ".join(p["id"] for p in too_few)]
        lines.append("")
    return lines, f"similar_{slug(target['name'])}_{args.league}"


def role_definitions():
    lines = ["## Role definitions (weights in scout.py ROLES)", ""]
    for role, w in ROLES.items():
        lines.append(f"- **{role}**: " + ", ".join(f"{METRICS[k][0]} {v}%" for k, v in w.items()))
    lines += ["", f"Score = weighted mean of league percentiles (pool: same league, {GRADE_POOL_MIN}+ league min; "
              f"ties count half). Cross accuracy needs {MIN_CROSS_ATTEMPTS}+ attempts. Missing metrics: "
              f"weights renormalised, flagged partial."]
    return lines


def cmd_role(players, args):
    if args.list or not args.role:
        return role_definitions(), "roles"
    weights = ROLES[args.role]
    pv = pool_values(players)
    ps = apply_filters(players, args)
    lines = [f"## Role score: {args.role} ({filter_desc(args)})", "",
             "> Weights: " + ", ".join(f"{k} {v}%" for k, v in weights.items())
             + f". Score 0-100 = weighted mean of league percentiles (pool: same league, {GRADE_POOL_MIN}+ "
               f"league min). Relative to each league; K1 and K2 scores are not comparable.", ""]
    for lg in ("K1", "K2"):
        group = [p for p in ps if p["lg"] == lg]
        if not group:
            continue
        small = [p for p in group if is_small(p, args.min_minutes)]
        pool = group if args.include_small else [p for p in group if not is_small(p, args.min_minutes)]
        scored, no_data = [], []
        for p in pool:
            sc, parts, partial = role_score(p, args.role, pv)
            (no_data.append(p) if sc is None else scored.append((sc, p, parts, partial)))
        scored.sort(key=lambda x: (-x[0], x[1]["id"]))
        if args.top:
            scored = scored[:args.top]
        rows = []
        for i, (sc, p, parts, partial) in enumerate(scored, 1):
            flags = [f for f in (sample_flag(p, args.min_minutes), "partial" if partial else "") if f]
            rows.append([i, p["id"], p["lg"], p["position"], kind_label(p), p["age"], fmt_minutes(p), f"{sc:.1f}"]
                        + ["-" if parts[k] is None else f"{parts[k]:.1f}" for k in weights] + ["; ".join(flags)])
        lines += [f"### {lg}", ""]
        lines += table(["#", "Player", "Lg", "Pos", "Type", "Age", "League min", "Score"]
                       + [f"{k} p ({w}%)" for k, w in weights.items()] + ["Flag"], rows)
        if small and not args.include_small:
            lines += ["", f"Excluded as small sample (<{args.min_minutes} min): {len(small)} players"]
        if no_data:
            lines += ["", "No data for this role: " + ", ".join(p["id"] for p in no_data)]
        lines.append("")
    return lines, f"role_{args.role}_{args.league}"


def cmd_rate(players, args):
    p = resolve(players, args.player)
    new = {a: getattr(args, a) for a in RATING_ATTRS if getattr(args, a) is not None}
    if not new:
        die("Give at least one rating, e.g. --defending 7.")
    with open(DATA, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fields, rows = reader.fieldnames, list(reader)
    hits = [r for r in rows if r["name"] == p["name"] and r["team"] == p["team"]]
    if len(hits) != 1:
        die(f"Expected one CSV row for {p['id']}, found {len(hits)}.")
    changes = []
    for a, v in new.items():
        col = "rating_" + a
        changes.append(f"  {a}: {hits[0][col] or '-'} -> {v}")
        hits[0][col] = str(v)
    tmp = DATA + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, DATA)  # atomic: the CSV is either old or fully new
    print(f"My ratings updated for {p['id']} ({p['lg']}):")
    print("\n".join(changes))


def cmd_note(players, args):
    p = resolve(players, args.player)
    date = args.date or datetime.date.today().isoformat()
    path = watchlist_path(p)
    os.makedirs(WATCHLIST, exist_ok=True)
    text = ""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            text = f.read()
    headers = re.findall(r"^## (.+)$", text, re.M)
    with open(path, "a", encoding="utf-8") as f:
        if not text:
            f.write(f"# {p['id']} ({p['lg']})\n")
        if not headers or headers[-1].strip() != date:
            f.write(f"\n## {date}\n")
        f.write(f"- {args.text}\n")
    print(f"Note added for {p['id']} ({p['lg']}) on {date}: {os.path.relpath(path, ROOT)}")


def filter_slug(args):
    """Non-default filters as a filename suffix, e.g. '_sideL_age23_spec'."""
    parts = []
    if args.side:
        parts.append(f"side{args.side}")
    if args.max_age is not None:
        parts.append(f"age{args.max_age}")
    if args.specialists:
        parts.append("spec")
    if args.min_minutes != 600:
        parts.append(f"min{args.min_minutes}")
    if args.include_small:
        parts.append("small")
    if getattr(args, "top", None):
        parts.append(f"top{args.top}")
    if getattr(args, "combine", False):
        parts.append("combined")
    return "".join("_" + p for p in parts)


def save_report(lines, name, args):
    os.makedirs(REPORTS, exist_ok=True)
    date = datetime.date.today().isoformat()
    base = os.path.join(REPORTS, f"{date}_{name}{filter_slug(args)}")
    path, n = base + ".md", 2
    while os.path.exists(path):  # never overwrite an earlier save
        path, n = f"{base}_{n}.md", n + 1
    cmdline = "python3 scout.py " + " ".join(f'"{a}"' if " " in a else a for a in sys.argv[1:])
    with open(path, "x", encoding="utf-8") as f:
        f.write(f"<!-- generated {date}: {cmdline} -->\n\n" + "\n".join(lines) + "\n")
    print(f"\nSaved: {os.path.relpath(path, ROOT)}")


def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--league", choices=["K1", "K2", "all"], default="all")
    common.add_argument("--min-minutes", type=int, default=600)
    common.add_argument("--include-small", action="store_true", help="keep small-sample players in rankings")
    common.add_argument("--specialists", action="store_true", help="primary position LB/RB/LWB/RWB only")
    common.add_argument("--side", choices=["L", "R"], help="players with a left/right full-back role")
    common.add_argument("--max-age", type=int)
    common.add_argument("--save", action="store_true", help="also save output to reports/")

    parser = argparse.ArgumentParser(description="Full-back scouting, K League 1 & 2 (U24 focus)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", parents=[common], help="list players matching filters")
    rank = sub.add_parser("rank", parents=[common], help="rank by one metric, per league")
    rank.add_argument("--by", choices=list(METRICS), required=True)
    rank.add_argument("--top", type=int)
    rank.add_argument("--combine", action="store_true", help="rank K1 and K2 together (labeled)")
    cmp_ = sub.add_parser("compare", parents=[common], help="side-by-side comparison")
    cmp_.add_argument("players", nargs="+", metavar="Name@Team")
    show = sub.add_parser("show", parents=[common], help="one player's full profile")
    show.add_argument("player", metavar="Name@Team")
    note = sub.add_parser("note", help="add a dated watchlist note")
    note.add_argument("player", metavar="Name@Team")
    note.add_argument("text")
    note.add_argument("--date", help="YYYY-MM-DD (default: today)")
    grades = sub.add_parser("grades", parents=[common], help="stat grades (1-10) next to my ratings")
    grades.add_argument("players", nargs="+", metavar="Name@Team")
    sim = sub.add_parser("similar", parents=[common], help="players with the closest stat profile, per league")
    sim.add_argument("player", metavar="Name@Team")
    sim.add_argument("--top", type=int, default=10)
    role = sub.add_parser("role", parents=[common], help="role score (weighted percentiles), per league")
    role.add_argument("role", nargs="?", choices=list(ROLES))
    role.add_argument("--list", action="store_true", help="show role metrics and weights")
    role.add_argument("--top", type=int)
    rate = sub.add_parser("rate", help="set my own ratings (1-10) in the CSV")
    rate.add_argument("player", metavar="Name@Team")
    for a in RATING_ATTRS:
        rate.add_argument(f"--{a}", type=int, choices=range(1, 11), metavar="1-10")
    sub.add_parser("metrics", help="list metric keys for rank --by")
    args = parser.parse_args()

    players = load()
    if args.cmd == "note":
        return cmd_note(players, args)
    if args.cmd == "rate":
        return cmd_rate(players, args)
    if args.cmd == "metrics":
        for k, (label, kind, cols, _) in METRICS.items():
            print(f"{k:14} {label} [{kind}: {'+'.join(cols)}]")
        return
    if args.cmd == "compare" and len(args.players) < 2:
        die("compare needs at least two players.")
    cmds = {"list": cmd_list, "rank": cmd_rank, "compare": cmd_compare, "show": cmd_show, "grades": cmd_grades,
            "similar": cmd_similar, "role": cmd_role}
    lines, name = cmds[args.cmd](players, args)
    print("\n".join(lines))
    if args.save:
        save_report(lines, name, args)


if __name__ == "__main__":
    main()
