"""KOSPI200 master_panel_v5 시각화 — 메인 (Overview) 페이지."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))
from utils.data_loader import load_panel, load_ticker_names

st.set_page_config(
    page_title="KOSPI200 Panel Explorer",
    page_icon="📊",
    layout="wide",
)

st.title("📊 KOSPI200 Master Panel Explorer (v5)")
st.caption("data/processed/v5/master_panel_v5.parquet — 74 컬럼 × 1,237,708 행")

df = load_panel()
names = load_ticker_names()

col1, col2, col3, col4 = st.columns(4)
col1.metric("총 행 수", f"{len(df):,}")
col2.metric("컬럼 수", f"{len(df.columns)}")
col3.metric("종목 수", f"{df['ticker'].nunique()}")
col4.metric("거래일", f"{df['date'].nunique():,}")

st.divider()

st.subheader("📅 기간 분포")
yearly = df.groupby(df["date"].str[:4]).size().reset_index(name="rows")
yearly.columns = ["year", "rows"]
fig = px.bar(yearly, x="year", y="rows", title="연도별 행 수")
st.plotly_chart(fig, use_container_width=True)

st.subheader("🔢 종목별 시작일 분포")
starts = df.groupby("ticker")["date"].min().reset_index(name="first_date")
starts["year"] = starts["first_date"].str[:4]
yearly_starts = starts.groupby("year").size().reset_index(name="ticker_count")
fig2 = px.bar(yearly_starts, x="year", y="ticker_count", title="종목 첫 등장 연도")
st.plotly_chart(fig2, use_container_width=True)

st.subheader("🏷️ 컬럼 그룹별 개요")
col_groups = {
    "식별자": ["date", "ticker"],
    "가격": ["open", "high", "low", "close", "volume"],
    "시가총액": ["market_cap", "listed_shares", "trading_value"],
    "수급 raw": ["inst_net", "corp_net", "indiv_net", "foreign_net", "total_net"],
    "수급 정규화": ["inst_net_pct", "corp_net_pct", "indiv_net_pct", "foreign_net_pct"],
    "수익률": ["log_return"],
    "기술지표": ["rsi_14", "macd", "macd_hist", "macd_signal", "bb_lower", "bb_middle",
              "bb_upper", "bb_pct", "atr_14", "atr_pct", "sma_20", "sma_60",
              "ema_12", "ema_26", "volatility_20"],
    "분할/거래정지": ["split_ratio_today", "days_since_split", "is_post_split_30d",
                "is_volume_zero", "is_halt_resume"],
    "KOSPI/시장": ["kospi_close", "kospi_return", "kospi_volatility_20",
              "is_market_stress", "excess_return"],
    "정규화 z-score": ["volume_norm_30", "macd_z252", "rsi_z63", "atr_pct_z252"],
    "매크로 raw": ["macro_kor_base_rate", "macro_usdkrw", "macro_kor_bond_3y",
              "macro_cpi", "macro_ip", "macro_m2", "macro_export", "macro_gdp_real"],
    "매크로 파생": ["macro_usdkrw_chg_5d", "macro_usdkrw_chg_20d", "macro_cpi_yoy",
               "macro_gdp_yoy", "macro_export_yoy", "macro_m2_yoy",
               "macro_kor_base_rate_chg_1m", "macro_kor_bond_3y_chg_5d"],
    "공매도": ["short_volume", "short_total_volume", "short_ratio_pct",
            "short_volume_pct_volume"],
    "학습 플래그": ["days_since_listing", "days_to_delisting", "is_pre_delisting_30d",
              "is_short_ban", "is_pit_universe_kospi200"],
}

rows = []
for group, cols in col_groups.items():
    cols_in_df = [c for c in cols if c in df.columns]
    miss_total = sum(df[c].isna().sum() for c in cols_in_df)
    rows.append({
        "그룹": group,
        "컬럼 수": len(cols_in_df),
        "결측 합계": f"{miss_total:,}",
        "컬럼 목록": ", ".join(cols_in_df),
    })
group_df = pd.DataFrame(rows)
st.dataframe(group_df, use_container_width=True, hide_index=True)

st.divider()
st.info("좌측 사이드바에서 페이지를 선택하세요. 종목 상세 / 수급 분석 / 매크로 / 플래그 분포 / 이상치 검사")
