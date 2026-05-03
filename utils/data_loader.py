"""master_panel_v5 로딩 + Streamlit 캐싱.

데이터 디렉토리 우선순위:
  1. KOSPI_DATA_DIR 환경변수 (있으면 그 디렉토리)
  2. web/data/ (기본 번들 위치 — gitignore됨)

각 디렉토리 안에서 파일 탐색 순서:
  - processed/v5/master_panel_v5.parquet  (풀 데이터)
  - processed/v5/master_panel_v5_sample.csv  (샘플 fallback)
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import streamlit as st

WEB_ROOT = Path(__file__).parent.parent
DEFAULT_DATA_DIR = WEB_ROOT / "data"


def _resolve_data_dir() -> Path:
    env = os.environ.get("KOSPI_DATA_DIR")
    if env:
        return Path(env).expanduser()
    return DEFAULT_DATA_DIR


def _resolve_panel_source() -> tuple[Path, str]:
    """(path, kind) — kind ∈ {'parquet', 'sample_csv'}."""
    base = _resolve_data_dir()
    parquet = base / "processed/v5/master_panel_v5.parquet"
    if parquet.exists():
        return parquet, "parquet"
    sample = base / "processed/v5/master_panel_v5_sample.csv"
    if sample.exists():
        return sample, "sample_csv"
    raise FileNotFoundError(
        f"데이터 파일을 찾을 수 없습니다.\n"
        f"확인 위치:\n  - {parquet}\n  - {sample}\n"
        f"KOSPI_DATA_DIR 환경변수로 디렉토리를 지정하거나, "
        f"web/data/processed/v5/ 아래에 파일을 두세요."
    )


def _resolve_universe_path() -> Path:
    return _resolve_data_dir() / "_meta/kospi200_universe_by_year.csv"


@st.cache_data(show_spinner="📦 master_panel 로딩...")
def load_panel() -> pd.DataFrame:
    path, kind = _resolve_panel_source()
    df = pd.read_csv(path) if kind == "sample_csv" else pd.read_parquet(path)
    df["ticker"] = df["ticker"].astype(str).str.zfill(6)
    return df


def get_data_source_info() -> tuple[str, str]:
    """(kind, displayPath) — UI 배너용."""
    path, kind = _resolve_panel_source()
    return kind, str(path)


@st.cache_data(show_spinner=False)
def load_ticker_names() -> dict[str, str]:
    universe = pd.read_csv(_resolve_universe_path(), dtype={"ticker": str})
    universe = universe[universe["ticker"].notna()]
    name_map = (
        universe.groupby("ticker")["name"]
        .last()
        .to_dict()
    )
    return name_map


@st.cache_data(show_spinner=False)
def get_ticker_options() -> list[tuple[str, str]]:
    """[(ticker, '005930 - 삼성전자'), ...] 형식."""
    names = load_ticker_names()
    df = load_panel()
    tickers = sorted(df["ticker"].unique())
    return [(t, f"{t} - {names.get(t, '?')}") for t in tickers]
