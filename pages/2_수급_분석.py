"""수급 분석 — 외국인/기관/개인 net flow, 누적 flow, 수익률 상관."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.data_loader import get_ticker_options, load_panel, load_ticker_names

st.set_page_config(page_title="수급 분석", page_icon="💸", layout="wide")
st.title("💸 수급 분석 — 외국인 / 기관 / 개인")

df = load_panel()
df = df.assign(date_dt=pd.to_datetime(df["date"]))

mode = st.radio(
    "분석 대상",
    options=["시장 전체 (PIT KOSPI200)", "종목별"],
    horizontal=True,
)

NET_COLS = [
    ("foreign_net", "foreign_net_pct", "외국인", "blue"),
    ("inst_net", "inst_net_pct", "기관", "green"),
    ("indiv_net", "indiv_net_pct", "개인", "red"),
    ("corp_net", "corp_net_pct", "법인", "purple"),
]


def _date_filter(g: pd.DataFrame, key: str) -> pd.DataFrame:
    if g.empty:
        return g
    min_d, max_d = g["date_dt"].min().date(), g["date_dt"].max().date()
    if min_d == max_d:
        return g
    date_range = st.slider(
        "기간",
        min_value=min_d,
        max_value=max_d,
        value=(min_d, max_d),
        key=key,
    )
    return g[(g["date_dt"].dt.date >= date_range[0]) & (g["date_dt"].dt.date <= date_range[1])]


if mode == "시장 전체 (PIT KOSPI200)":
    g_all = df[df["is_pit_universe_kospi200"] == 1]
    agg_map = {c: "sum" for c, _, _, _ in NET_COLS}
    agg_map["log_return"] = "mean"
    agg_map["kospi_return"] = "first"
    daily = (
        g_all.groupby("date_dt", as_index=False)
        .agg(agg_map)
        .sort_values("date_dt")
        .reset_index(drop=True)
    )
    daily = _date_filter(daily, key="date_market")

    st.markdown(f"### PIT 유니버스 합산 — {len(daily):,}일")

    cols = st.columns(4)
    for col, (raw, _pct, label, _color) in zip(cols, NET_COLS):
        total = daily[raw].sum() / 1e8
        col.metric(f"{label} 누적 (억원)", f"{total:,.0f}")

    fig = make_subplots(
        rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.04,
        row_heights=[0.4, 0.4, 0.2],
        subplot_titles=("일별 Net Flow (원)", "누적 Net Flow (원)", "KOSPI 일수익률"),
    )
    for raw, _pct, label, color in NET_COLS:
        fig.add_trace(
            go.Bar(x=daily["date_dt"], y=daily[raw], name=label, marker_color=color, opacity=0.7),
            row=1, col=1,
        )
    for raw, _pct, label, color in NET_COLS:
        cum = daily[raw].fillna(0).cumsum()
        fig.add_trace(
            go.Scatter(x=daily["date_dt"], y=cum, name=f"{label} 누적", line=dict(color=color, width=1.5)),
            row=2, col=1,
        )
    fig.add_trace(
        go.Scatter(x=daily["date_dt"], y=daily["kospi_return"], name="KOSPI return", line=dict(color="black", width=1)),
        row=3, col=1,
    )
    fig.update_layout(
        height=900, barmode="relative",
        legend=dict(orientation="h", y=-0.05, x=0),
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("📊 수급 ↔ KOSPI 수익률 상관")
    corr_rows = []
    for raw, _pct, label, _color in NET_COLS:
        sub = daily[[raw, "kospi_return"]].dropna()
        if len(sub) > 5:
            corr_rows.append({
                "투자주체": label,
                "당일 corr": round(sub[raw].corr(sub["kospi_return"]), 4),
                "다음날 lead corr": round(sub[raw].corr(sub["kospi_return"].shift(-1)), 4),
            })
    st.dataframe(pd.DataFrame(corr_rows), use_container_width=True, hide_index=True)

else:
    options = get_ticker_options()
    names = load_ticker_names()
    default_idx = next((i for i, (t, _) in enumerate(options) if t == "005930"), 0)
    selected = st.selectbox(
        "종목 선택",
        options=[label for _, label in options],
        index=default_idx,
    )
    ticker = selected.split(" - ")[0]
    name = names.get(ticker, "?")

    g = df[df["ticker"] == ticker].sort_values("date_dt").reset_index(drop=True)
    g = _date_filter(g, key=f"date_{ticker}")

    st.markdown(f"### {ticker} {name} — {len(g):,}행")

    cols = st.columns(4)
    for col, (raw, _pct, label, _color) in zip(cols, NET_COLS):
        total = g[raw].sum() / 1e8
        col.metric(f"{label} 누적 (억원)", f"{total:,.0f}")

    fig = make_subplots(
        rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.04,
        row_heights=[0.4, 0.4, 0.2],
        subplot_titles=("일별 Net Flow (시총 비율 %)", "누적 Net Flow (원)", "log_return"),
    )
    for _raw, pct, label, color in NET_COLS:
        fig.add_trace(
            go.Scatter(x=g["date_dt"], y=g[pct], name=f"{label} %", line=dict(color=color, width=1)),
            row=1, col=1,
        )
    for raw, _pct, label, color in NET_COLS:
        cum = g[raw].fillna(0).cumsum()
        fig.add_trace(
            go.Scatter(x=g["date_dt"], y=cum, name=f"{label} 누적", line=dict(color=color, width=1.5)),
            row=2, col=1,
        )
    fig.add_trace(
        go.Scatter(x=g["date_dt"], y=g["log_return"], name="log_return", line=dict(color="black", width=1)),
        row=3, col=1,
    )
    fig.update_layout(height=900, legend=dict(orientation="h", y=-0.05, x=0))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("📊 종목 수급 ↔ 수익률 상관")
    corr_rows = []
    for _raw, pct, label, _color in NET_COLS:
        sub = g[[pct, "log_return"]].dropna()
        if len(sub) > 5:
            corr_rows.append({
                "투자주체": label,
                "당일 corr": round(sub[pct].corr(sub["log_return"]), 4),
                "다음날 lead corr": round(sub[pct].corr(sub["log_return"].shift(-1)), 4),
            })
    st.dataframe(pd.DataFrame(corr_rows), use_container_width=True, hide_index=True)
