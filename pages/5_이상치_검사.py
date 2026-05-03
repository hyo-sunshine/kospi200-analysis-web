"""이상치 검사 — 극단 log_return / 거래정지 후 점프 / 결측 패턴."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.data_loader import load_panel, load_ticker_names

st.set_page_config(page_title="이상치 검사", page_icon="⚠️", layout="wide")
st.title("⚠️ 이상치 검사")

df = load_panel()
df = df.assign(date_dt=pd.to_datetime(df["date"]))
names = load_ticker_names()

threshold_pct = st.slider(
    "log_return 절대값 임계 (%)",
    min_value=5.0, max_value=50.0, value=30.0, step=1.0,
)
threshold = threshold_pct / 100.0

st.subheader(f"📛 |log_return| > {threshold_pct:.0f}% 행")
mask = df["log_return"].abs() > threshold
extreme = df.loc[mask, [
    "date", "ticker", "open", "high", "low", "close", "volume",
    "log_return", "split_ratio_today", "is_volume_zero", "is_halt_resume",
    "is_post_split_30d", "is_market_stress", "is_pre_delisting_30d",
]].copy()
extreme["name"] = extreme["ticker"].map(lambda t: names.get(t, "?"))
extreme["log_return_pct"] = extreme["log_return"] * 100
extreme = extreme.sort_values("log_return", key=lambda s: s.abs(), ascending=False).reset_index(drop=True)


def _classify(row: pd.Series) -> str:
    reasons = []
    sr = row.get("split_ratio_today")
    if pd.notna(sr) and sr not in (0, 1.0):
        reasons.append(f"분할(x{sr:.3f})")
    if row.get("is_post_split_30d", 0) == 1:
        reasons.append("post_split_30d")
    if row.get("is_halt_resume", 0) == 1:
        reasons.append("halt_resume")
    if row.get("is_pre_delisting_30d", 0) == 1:
        reasons.append("pre_delisting")
    if row.get("is_market_stress", 0) == 1:
        reasons.append("market_stress")
    return ", ".join(reasons) or "?"


extreme["사유 추정"] = extreme.apply(_classify, axis=1)

st.metric("초과 행 수", f"{len(extreme):,}")
st.dataframe(
    extreme[["date", "ticker", "name", "close", "volume", "log_return_pct",
             "split_ratio_today", "사유 추정"]].head(300),
    use_container_width=True, hide_index=True,
)

st.subheader("📊 사유 추정 분포 (전체 임계 초과 행)")
reason_counts = extreme["사유 추정"].value_counts().reset_index()
reason_counts.columns = ["사유", "행 수"]
fig = px.bar(reason_counts.head(20), x="사유", y="행 수", title="상위 20")
fig.update_layout(xaxis_tickangle=-30, height=400)
st.plotly_chart(fig, use_container_width=True)

st.subheader("📐 log_return 분포 전체")
ret = df["log_return"].dropna()
c1, c2, c3, c4 = st.columns(4)
c1.metric("min", f"{ret.min() * 100:.2f}%")
c2.metric("max", f"{ret.max() * 100:.2f}%")
c3.metric("std", f"{ret.std() * 100:.3f}%")
c4.metric("|x|>30% 비율", f"{(ret.abs() > 0.3).mean() * 100:.4f}%")

clip = st.slider("히스토그램 표시 범위(%)", 5, 50, 20)
fig2 = px.histogram(
    (ret.clip(-clip / 100, clip / 100) * 100).rename("log_return %"),
    nbins=200, title=f"log_return 히스토그램 (±{clip}%로 클리핑)",
)
st.plotly_chart(fig2, use_container_width=True)

st.subheader("🕳️ 컬럼별 결측 행수 / 비율")
miss = df.isna().sum().reset_index()
miss.columns = ["column", "missing_rows"]
miss["ratio_pct"] = miss["missing_rows"] / len(df) * 100
miss = miss[miss["missing_rows"] > 0].sort_values("missing_rows", ascending=False).reset_index(drop=True)
st.dataframe(miss, use_container_width=True, hide_index=True)

st.subheader("⏸️ is_volume_zero 직후 거래 재개 시 log_return 분포")
df_sorted = df.sort_values(["ticker", "date_dt"])
prev_zero = df_sorted.groupby("ticker")["is_volume_zero"].shift(1) == 1
resume_returns = df_sorted.loc[prev_zero & (df_sorted["is_volume_zero"] == 0), "log_return"].dropna()
if len(resume_returns):
    c1, c2, c3 = st.columns(3)
    c1.metric("표본 수", f"{len(resume_returns):,}")
    c2.metric("|x|>10% 비율", f"{(resume_returns.abs() > 0.1).mean() * 100:.2f}%")
    c3.metric("std", f"{resume_returns.std() * 100:.3f}%")
    fig3 = px.histogram(
        (resume_returns.clip(-0.5, 0.5) * 100).rename("재개일 log_return %"),
        nbins=120, title="거래정지 직후 재개일 수익률 분포",
    )
    st.plotly_chart(fig3, use_container_width=True)
else:
    st.info("거래정지 직후 재개 데이터 없음.")
