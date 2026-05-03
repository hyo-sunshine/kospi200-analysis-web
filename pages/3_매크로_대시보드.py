"""매크로 대시보드 — KOSPI 지수 + ECOS 8종 매크로."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.data_loader import load_panel

st.set_page_config(page_title="매크로 대시보드", page_icon="🌏", layout="wide")
st.title("🌏 매크로 대시보드 — KOSPI + ECOS")

df = load_panel()

MACRO_COLS = [
    "date", "kospi_close", "kospi_return", "kospi_volatility_20",
    "is_market_stress",
    "macro_kor_base_rate", "macro_kor_bond_3y",
    "macro_usdkrw", "macro_usdkrw_chg_5d", "macro_usdkrw_chg_20d",
    "macro_cpi", "macro_cpi_yoy",
    "macro_ip",
    "macro_m2", "macro_m2_yoy",
    "macro_export", "macro_export_yoy",
    "macro_gdp_real", "macro_gdp_yoy",
    "macro_kor_base_rate_chg_1m", "macro_kor_bond_3y_chg_5d",
]
macro = df.drop_duplicates("date")[MACRO_COLS].copy()
macro["date_dt"] = pd.to_datetime(macro["date"])
macro = macro.sort_values("date_dt").reset_index(drop=True)

min_d, max_d = macro["date_dt"].min().date(), macro["date_dt"].max().date()
date_range = st.slider("기간", min_value=min_d, max_value=max_d, value=(min_d, max_d))
macro = macro[(macro["date_dt"].dt.date >= date_range[0]) & (macro["date_dt"].dt.date <= date_range[1])]

st.caption(f"{date_range[0]} ~ {date_range[1]}  |  {len(macro):,}일")

st.subheader("📈 KOSPI 지수")
fig = make_subplots(
    rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.04,
    row_heights=[0.5, 0.25, 0.25],
    subplot_titles=("KOSPI close", "KOSPI 일수익률", "KOSPI 20일 변동성 + market_stress"),
)
fig.add_trace(go.Scatter(x=macro["date_dt"], y=macro["kospi_close"], name="KOSPI", line=dict(color="black")), row=1, col=1)
fig.add_trace(go.Scatter(x=macro["date_dt"], y=macro["kospi_return"], name="return", line=dict(color="steelblue", width=1)), row=2, col=1)
fig.add_trace(go.Scatter(x=macro["date_dt"], y=macro["kospi_volatility_20"], name="vol_20", line=dict(color="orange")), row=3, col=1)
stress = macro[macro["is_market_stress"] == 1]
fig.add_trace(
    go.Scatter(x=stress["date_dt"], y=stress["kospi_volatility_20"], mode="markers",
               name="market_stress", marker=dict(color="red", size=4)),
    row=3, col=1,
)
fig.update_layout(height=700, legend=dict(orientation="h", y=-0.05))
st.plotly_chart(fig, use_container_width=True)

st.subheader("💱 금리 & 환율")
fig2 = make_subplots(
    rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.05,
    subplot_titles=("기준금리(%) + 국고채 3년(%)", "USD/KRW + 5D/20D 변화율"),
)
fig2.add_trace(go.Scatter(x=macro["date_dt"], y=macro["macro_kor_base_rate"], name="기준금리", line=dict(color="darkblue")), row=1, col=1)
fig2.add_trace(go.Scatter(x=macro["date_dt"], y=macro["macro_kor_bond_3y"], name="국고채 3Y", line=dict(color="purple")), row=1, col=1)
fig2.add_trace(go.Scatter(x=macro["date_dt"], y=macro["macro_usdkrw"], name="USD/KRW", line=dict(color="green")), row=2, col=1)
fig2.add_trace(go.Scatter(x=macro["date_dt"], y=macro["macro_usdkrw_chg_5d"], name="5D 변화율", line=dict(color="orange", width=1)), row=2, col=1)
fig2.add_trace(go.Scatter(x=macro["date_dt"], y=macro["macro_usdkrw_chg_20d"], name="20D 변화율", line=dict(color="red", width=1, dash="dot")), row=2, col=1)
fig2.update_layout(height=600, legend=dict(orientation="h", y=-0.05))
st.plotly_chart(fig2, use_container_width=True)

st.subheader("🏭 물가 / 실물 / 수출")
fig3 = make_subplots(
    rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.04,
    row_heights=[0.34, 0.33, 0.33],
    subplot_titles=("CPI (level + YoY %)", "산업생산 IP (level)", "수출 (level + YoY %)"),
)
fig3.add_trace(go.Scatter(x=macro["date_dt"], y=macro["macro_cpi"], name="CPI", line=dict(color="darkred")), row=1, col=1)
fig3.add_trace(go.Scatter(x=macro["date_dt"], y=macro["macro_cpi_yoy"] * 100, name="CPI YoY %", line=dict(color="orange", dash="dot")), row=1, col=1)
fig3.add_trace(go.Scatter(x=macro["date_dt"], y=macro["macro_ip"], name="IP", line=dict(color="teal")), row=2, col=1)
fig3.add_trace(go.Scatter(x=macro["date_dt"], y=macro["macro_export"], name="수출", line=dict(color="navy")), row=3, col=1)
fig3.add_trace(go.Scatter(x=macro["date_dt"], y=macro["macro_export_yoy"] * 100, name="수출 YoY %", line=dict(color="red", dash="dot")), row=3, col=1)
fig3.update_layout(height=800, legend=dict(orientation="h", y=-0.05))
st.plotly_chart(fig3, use_container_width=True)

st.subheader("💰 통화량 & GDP")
fig4 = make_subplots(
    rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.05,
    subplot_titles=("M2 (level + YoY %)", "실질 GDP (level + YoY %)"),
)
fig4.add_trace(go.Scatter(x=macro["date_dt"], y=macro["macro_m2"], name="M2", line=dict(color="darkgreen")), row=1, col=1)
fig4.add_trace(go.Scatter(x=macro["date_dt"], y=macro["macro_m2_yoy"] * 100, name="M2 YoY %", line=dict(color="lime", dash="dot")), row=1, col=1)
fig4.add_trace(go.Scatter(x=macro["date_dt"], y=macro["macro_gdp_real"], name="실질 GDP", line=dict(color="brown")), row=2, col=1)
fig4.add_trace(go.Scatter(x=macro["date_dt"], y=macro["macro_gdp_yoy"] * 100, name="GDP YoY %", line=dict(color="orange", dash="dot")), row=2, col=1)
fig4.update_layout(height=600, legend=dict(orientation="h", y=-0.05))
st.plotly_chart(fig4, use_container_width=True)

st.divider()
st.subheader("📋 매크로 컬럼 요약 (기간 내)")
summary = macro.drop(columns=["date", "date_dt"]).describe().T
summary["missing"] = macro.drop(columns=["date", "date_dt"]).isna().sum().values
st.dataframe(summary, use_container_width=True)
