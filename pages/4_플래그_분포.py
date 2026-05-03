"""플래그 분포 — is_* 플래그 시간/종목 분포."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.data_loader import load_panel, load_ticker_names

st.set_page_config(page_title="플래그 분포", page_icon="🚦", layout="wide")
st.title("🚦 학습 플래그 분포")

df = load_panel()
df = df.assign(
    date_dt=pd.to_datetime(df["date"]),
    year=pd.to_datetime(df["date"]).dt.year,
)
names = load_ticker_names()

FLAGS = [
    "is_volume_zero",
    "is_halt_resume",
    "is_post_split_30d",
    "is_market_stress",
    "is_pre_delisting_30d",
    "is_short_ban",
    "is_pit_universe_kospi200",
]
flags_present = [f for f in FLAGS if f in df.columns]

st.subheader("📊 플래그 별 1 / 0 요약")
rows = []
for f in flags_present:
    ones = int(df[f].sum())
    total = len(df)
    rows.append({
        "플래그": f,
        "1 행 수": f"{ones:,}",
        "비율": f"{ones / total * 100:.3f}%",
        "1 종목 수": int((df.groupby("ticker")[f].sum() > 0).sum()),
    })
st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

st.subheader("📅 연도별 플래그 1 행 수")
default_flag = "is_market_stress" if "is_market_stress" in flags_present else flags_present[0]
selected_flag = st.selectbox("플래그 선택", flags_present, index=flags_present.index(default_flag))

yearly = df.groupby("year")[selected_flag].agg(["sum", "count"]).reset_index()
yearly["ratio_pct"] = yearly["sum"] / yearly["count"] * 100

c1, c2 = st.columns(2)
with c1:
    fig = px.bar(yearly, x="year", y="sum", title=f"{selected_flag} — 연도별 1 행 수")
    st.plotly_chart(fig, use_container_width=True)
with c2:
    fig2 = px.line(yearly, x="year", y="ratio_pct", markers=True,
                   title=f"{selected_flag} — 연도별 비율(%)")
    st.plotly_chart(fig2, use_container_width=True)

st.subheader("🏷️ 종목별 누적 1 회수 (Top 30)")
per_ticker = df.groupby("ticker")[selected_flag].sum().sort_values(ascending=False).head(30).reset_index()
per_ticker["name"] = per_ticker["ticker"].map(lambda t: names.get(t, "?"))
per_ticker["label"] = per_ticker["ticker"] + " " + per_ticker["name"]
fig3 = px.bar(per_ticker, x="label", y=selected_flag,
              title=f"{selected_flag} — 종목별 1 누적 (상위 30)")
fig3.update_layout(xaxis_tickangle=-45, height=500)
st.plotly_chart(fig3, use_container_width=True)

if "is_pit_universe_kospi200" in df.columns:
    st.subheader("🌐 일별 PIT KOSPI200 유니버스 크기")
    pit_daily = df.groupby("date_dt")["is_pit_universe_kospi200"].sum().reset_index()
    pit_daily.columns = ["date", "n_tickers"]
    fig4 = px.line(pit_daily, x="date", y="n_tickers",
                   title="is_pit_universe_kospi200 = 1 인 종목 수 (일자별)")
    fig4.add_hline(y=200, line_dash="dash", line_color="red", annotation_text="200")
    st.plotly_chart(fig4, use_container_width=True)

st.subheader("🔥 일별 플래그 합계 추이 (PIT 제외)")
non_pit = [f for f in flags_present if f != "is_pit_universe_kospi200"]
daily_flags = df.groupby("date_dt")[non_pit].sum().reset_index()
fig5 = go.Figure()
for f in non_pit:
    fig5.add_trace(go.Scatter(x=daily_flags["date_dt"], y=daily_flags[f], name=f, mode="lines"))
fig5.update_layout(height=500, title="일별 플래그=1 종목 수",
                   legend=dict(orientation="h", y=-0.15))
st.plotly_chart(fig5, use_container_width=True)
