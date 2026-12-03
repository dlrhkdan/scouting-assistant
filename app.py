"""Web UI for the scouting assistant (read-only).

Run: .venv/bin/streamlit run app.py

This file computes no numbers. Every table is the markdown that scout.py's own
commands produce, and the chart plots values returned by scout.metric_percentiles.
It never writes to the CSV (no rate/note here; use the terminal for those).
"""
import argparse

import altair as alt
import streamlit as st

import scout

SERIES = ["#2a78d6", "#eb6834"]  # categorical slots 1-2 (validated reference palette)

st.set_page_config(page_title="K League Full-back Scouting", layout="wide")


@st.cache_data
def load_players():
    return scout.load()


def run(cmd, **kw):
    """Call a scout.py command function and return its markdown, or an error message."""
    args = argparse.Namespace(**{**FILTERS, "save": False, **kw})
    try:
        lines, _ = cmd(PLAYERS, args)
    except SystemExit as e:  # scout.die() on bad input
        return None, str(e.code) if e.code not in (None, 2) else "scout.py could not answer this."
    return "\n".join(lines), None


def show_md(md, err):
    if err:
        st.error(err)
    else:
        st.markdown(md)


PLAYERS = load_players()
IDS = sorted(p["id"] for p in PLAYERS)
BY_ID = {p["id"]: p for p in PLAYERS}


def label(pid):
    p = BY_ID[pid]
    mins = "분 미상" if p["minutes"] is None else f"리그 {scout.fmt_minutes(p)}분"
    return f"{pid} ({p['lg']}, {p['age']}, {mins})"


def sample_notes(pid, pct):
    """Warnings for the comparison chart, from scout.py's own sample flag (600-min grading pool)."""
    p = BY_ID[pid]
    flag = scout.sample_flag(p, scout.GRADE_POOL_MIN)
    if all(v is None for v in pct.values()):
        why = "2026 리그 기록 없음" if p["minutes"] is None else "백분위를 낼 지표 없음"
        return [f"{pid}: {why} ({flag or 'ok'}) — 막대 없음."]
    if flag.startswith("small sample"):
        return [f"{pid}: {flag} (리그 {scout.fmt_minutes(p)}분, 600분 미만) — 백분위를 믿기 어렵습니다."]
    if flag:
        return [f"{pid}: {flag} (리그 {scout.fmt_minutes(p)}분)."]
    return []


# ---------- sidebar filters ----------
st.sidebar.header("필터")
league = st.sidebar.radio("리그", ["all", "K1", "K2"], horizontal=True,
                          format_func=lambda x: {"all": "전체 (리그별 표)", "K1": "K1", "K2": "K2"}[x])
use_age = st.sidebar.checkbox("나이 제한", value=True)
max_age = st.sidebar.number_input("최대 나이", 16, 40, 24, disabled=not use_age)
side = st.sidebar.radio("측면", ["", "L", "R"], horizontal=True,
                        format_func=lambda x: {"": "전체", "L": "왼쪽", "R": "오른쪽"}[x])
specialists = st.sidebar.checkbox("전문 풀백만 (첫 포지션 LB/RB/LWB/RWB)")
min_minutes = st.sidebar.number_input("최소 리그 출전시간", 0, 4000, 600, step=100)
include_small = st.sidebar.checkbox("소표본 포함 (small sample)")
FILTERS = dict(league=league, max_age=int(max_age) if use_age else None, side=side or None,
               specialists=specialists, min_minutes=int(min_minutes), include_small=include_small)
st.sidebar.caption("데이터: FotMob, 2026-12-03 기준. 모든 숫자는 scout.py가 계산합니다.")

st.title("K리그 풀백 스카우팅")
tab_rank, tab_cmp, tab_player = st.tabs(["순위표", "두 선수 비교", "선수 상세"])

# ---------- ranking ----------
with tab_rank:
    mode = st.radio("순위 기준", ["지표 하나", "역할 점수"], horizontal=True)
    top = st.number_input("리그별 상위 N명 (0 = 전체)", 0, 200, 15)
    if mode == "지표 하나":
        by = st.selectbox("지표", list(scout.METRICS), format_func=lambda k: scout.METRICS[k][0])
        show_md(*run(scout.cmd_rank, by=by, top=int(top) or None, combine=False))
    else:
        role = st.selectbox("역할", list(scout.ROLES))
        show_md(*run(scout.cmd_role, role=role, list=False, top=int(top) or None))

# ---------- comparison ----------
with tab_cmp:
    c1, c2 = st.columns(2)
    a = c1.selectbox("선수 A", IDS, index=None, format_func=label, placeholder="이름으로 검색")
    b = c2.selectbox("선수 B", IDS, index=None, format_func=label, placeholder="이름으로 검색")
    if a and b and a != b:
        rows, notes = [], []
        for pid in (a, b):
            pct = scout.metric_percentiles(PLAYERS, BY_ID[pid])
            notes += sample_notes(pid, pct)
            for k, v in pct.items():
                if v is not None:
                    rows.append({"player": f"{pid} ({BY_ID[pid]['lg']})", "metric": scout.METRICS[k][0],
                                 "percentile": round(v, 1), "value": scout.fmt_metric(BY_ID[pid], k)})
        st.subheader("리그 내 백분위 비교")
        if BY_ID[a]["lg"] != BY_ID[b]["lg"]:
            st.warning(f"리그가 다릅니다 ({BY_ID[a]['lg']} vs {BY_ID[b]['lg']}). 백분위는 각자 자기 리그 기준이라 "
                       "같은 숫자라도 같은 수준이 아닙니다.")
        for n in notes:
            st.warning(n)
        st.caption("각 선수는 자기 리그(600분 이상 풀백) 기준 백분위입니다. K1과 K2 선수를 비교하면 "
                   "리그 수준 차이는 반영되지 않습니다. 막대가 없으면 데이터가 없거나 크로스 시도 10회 미만입니다.")
        order = [scout.METRICS[k][0] for k in scout.SIMILAR_METRICS]
        names = [f"{pid} ({BY_ID[pid]['lg']})" for pid in (a, b)]
        chart = alt.Chart(alt.Data(values=rows)).mark_bar(cornerRadiusEnd=4, height={"band": 0.8}).encode(
            y=alt.Y("metric:N", sort=order, title=None),
            yOffset=alt.YOffset("player:N", sort=names),
            x=alt.X("percentile:Q", scale=alt.Scale(domain=[0, 100]), title="리그 내 백분위 (0–100)"),
            color=alt.Color("player:N", sort=names, scale=alt.Scale(domain=names, range=SERIES),
                            legend=alt.Legend(orient="top", title=None)),
            tooltip=[alt.Tooltip("player:N", title="선수"), alt.Tooltip("metric:N", title="지표"),
                     alt.Tooltip("value:N", title="값"), alt.Tooltip("percentile:Q", title="백분위")],
        ).properties(height=440)
        st.altair_chart(chart, width="stretch")
        show_md(*run(scout.cmd_compare, players=[a.replace(" @ ", "@"), b.replace(" @ ", "@")]))
    elif a and a == b:
        st.warning("서로 다른 두 선수를 골라 주세요.")
    else:
        st.info("비교할 선수 두 명을 고르세요.")

# ---------- player detail ----------
with tab_player:
    pid = st.selectbox("선수", IDS, index=None, format_func=label, placeholder="이름으로 검색", key="detail")
    if pid:
        q = pid.replace(" @ ", "@")
        show_md(*run(scout.cmd_show, player=q))
        st.divider()
        sim_top = st.number_input("비슷한 선수: 리그별 상위 N명", 1, 50, 10)
        show_md(*run(scout.cmd_similar, player=q, top=int(sim_top)))
    else:
        st.info("선수를 고르면 프로필, 기록 등급, 비슷한 선수가 나옵니다.")
