"""종목 상세 — 특정 ticker의 OHLCV + 기술지표 + 수익률 + 수급."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.data_loader import get_ticker_options, load_panel, load_ticker_names

st.set_page_config(page_title="종목 상세", page_icon="🔍", layout="wide")
st.title("🔍 종목 상세")

df = load_panel()
options = get_ticker_options()
names = load_ticker_names()

col1, col2 = st.columns([1, 2])
with col1:
    default_idx = 0
    for i, (t, _) in enumerate(options):
        if t == "005930":
            default_idx = i
            break
    selected_label = st.selectbox(
        "종목 선택",
        options=[label for _, label in options],
        index=default_idx,
    )
ticker = selected_label.split(" - ")[0]
name = names.get(ticker, "?")

g = df[df["ticker"] == ticker].copy()
g["date_dt"] = pd.to_datetime(g["date"])
g = g.sort_values("date_dt").reset_index(drop=True)

with col2:
    min_d, max_d = g["date_dt"].min().date(), g["date_dt"].max().date()
    date_range = st.slider(
        "기간",
        min_value=min_d,
        max_value=max_d,
        value=(min_d, max_d),
    )
g = g[(g["date_dt"].dt.date >= date_range[0]) & (g["date_dt"].dt.date <= date_range[1])]

st.markdown(f"### {ticker} {name} — {len(g):,}행")

m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("최근 종가", f"{g['close'].iloc[-1]:,.0f}원" if len(g) else "-")
m2.metric("기간 수익률", f"{(g['close'].iloc[-1]/g['close'].iloc[0]-1)*100:.2f}%" if len(g) > 1 else "-")
m3.metric("기간 평균 변동성(20D)", f"{g['volatility_20'].mean():.4f}" if len(g) else "-")
m4.metric("최근 시총", f"{g['market_cap'].iloc[-1]/1e12:.2f}조원" if len(g) and pd.notna(g['market_cap'].iloc[-1]) else "-")
m5.metric("거래정지일", f"{int(g['is_volume_zero'].sum())}일")

# OHLCV + Volume + 보조지표
fig = make_subplots(
    rows=4, cols=1, shared_xaxes=True,
    vertical_spacing=0.03,
    row_heights=[0.45, 0.18, 0.18, 0.19],
    subplot_titles=("Price (Candle + BB + SMA)", "Volume", "RSI 14", "MACD"),
)
fig.add_trace(
    go.Candlestick(
        x=g["date_dt"], open=g["open"], high=g["high"], low=g["low"], close=g["close"],
        name="OHLC", increasing_line_color="red", decreasing_line_color="blue",
    ), row=1, col=1,
)
for col, color, dash in [("bb_upper", "rgba(150,150,150,0.5)", "dot"),
                          ("bb_middle", "rgba(100,100,100,0.7)", "solid"),
                          ("bb_lower", "rgba(150,150,150,0.5)", "dot")]:
    fig.add_trace(go.Scatter(x=g["date_dt"], y=g[col], name=col, line=dict(color=color, dash=dash, width=1)), row=1, col=1)
fig.add_trace(go.Scatter(x=g["date_dt"], y=g["sma_20"], name="SMA 20", line=dict(color="orange", width=1)), row=1, col=1)
fig.add_trace(go.Scatter(x=g["date_dt"], y=g["sma_60"], name="SMA 60", line=dict(color="purple", width=1)), row=1, col=1)

fig.add_trace(go.Bar(x=g["date_dt"], y=g["volume"], name="Volume", marker_color="steelblue"), row=2, col=1)

fig.add_trace(go.Scatter(x=g["date_dt"], y=g["rsi_14"], name="RSI 14", line=dict(color="darkgreen")), row=3, col=1)
fig.add_hline(y=70, line_dash="dash", line_color="red", row=3, col=1)
fig.add_hline(y=30, line_dash="dash", line_color="green", row=3, col=1)

fig.add_trace(go.Bar(x=g["date_dt"], y=g["macd_hist"], name="MACD Hist", marker_color="gray"), row=4, col=1)
fig.add_trace(go.Scatter(x=g["date_dt"], y=g["macd"], name="MACD", line=dict(color="blue")), row=4, col=1)
fig.add_trace(go.Scatter(x=g["date_dt"], y=g["macd_signal"], name="Signal", line=dict(color="red")), row=4, col=1)

fig.update_layout(
    height=900, xaxis_rangeslider_visible=False,
    legend=dict(orientation="h", y=-0.05, x=0),
)
st.plotly_chart(fig, use_container_width=True)

st.divider()

st.subheader("📈 수익률 + 수급(시총 비율)")
fig2 = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.05,
                     row_heights=[0.5, 0.5],
                     subplot_titles=("log_return / excess_return", "Net Flow (시총 비율)"))
fig2.add_trace(go.Scatter(x=g["date_dt"], y=g["log_return"], name="log_return", line=dict(color="black", width=1)), row=1, col=1)
fig2.add_trace(go.Scatter(x=g["date_dt"], y=g["excess_return"], name="excess vs KOSPI", line=dict(color="orange", width=1)), row=1, col=1)
for col, color in [("foreign_net_pct", "blue"), ("inst_net_pct", "green"), ("indiv_net_pct", "red")]:
    fig2.add_trace(go.Scatter(x=g["date_dt"], y=g[col], name=col, line=dict(color=color, width=1)), row=2, col=1)
fig2.update_layout(height=500)
st.plotly_chart(fig2, use_container_width=True)

st.divider()
st.subheader("🚦 플래그 / 메타")
flags = ["is_volume_zero", "is_halt_resume", "is_post_split_30d", "is_market_stress",
         "is_pre_delisting_30d", "is_short_ban", "is_pit_universe_kospi200"]
flag_summary = {f: int(g[f].sum()) for f in flags if f in g.columns}
st.write(flag_summary)
