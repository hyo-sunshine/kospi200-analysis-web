# KOSPI200 Panel Explorer

`master_panel_v5.parquet` (KOSPI200 패널 데이터, 74컬럼 × 1.24M행)을 시각적으로 탐색하기 위한 Streamlit 대시보드.

ML 학습 전 데이터 sanity check, 종목/시장 패턴 탐색, 이상치/결측/플래그 분포 확인 용도.

## 페이지

| # | 페이지 | 내용 |
|---|---|---|
| 0 | **Overview** (`app.py`) | 데이터셋 메타, 컬럼 그룹 표, 연도/시작일 분포 |
| 1 | **종목 상세** | 종목별 캔들+BB+SMA, Volume, RSI, MACD, log/excess return, 수급 시총비, 플래그 요약 |
| 2 | **수급 분석** | 시장 전체(PIT) vs 종목별 외국인/기관/개인/법인 net flow + 누적 |
| 3 | **매크로 대시보드** | KOSPI 지수 + ECOS 8종 매크로 (환율/금리/CPI/GDP/M2/IP/수출/3년물) 추이, YoY/변화율 |
| 4 | **플래그 분포** | `is_*` 학습 플래그 1/0 비율 + 연도별 분포 |
| 5 | **이상치 검사** | \|log_return\| > 임계값 행 검사, 종목명/사유 추정 |

## 설치

```bash
git clone https://github.com/hyo-sunshine/kospi200-analysis-web.git
cd kospi200-analysis-web
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## 데이터

> **데이터 파일은 저장소에 포함되지 않습니다** (`.gitignore` 처리). 별도로 준비해야 합니다.

### 옵션 1 — 기본 위치에 두기

다음 경로에 파일을 두면 자동 인식:

```
web/data/
├── processed/v5/
│   ├── master_panel_v5.parquet              # 풀 데이터 (있으면 우선 사용)
│   └── master_panel_v5_sample.csv           # 샘플 fallback (둘 중 하나 필수)
└── _meta/
    └── kospi200_universe_by_year.csv        # ticker → name 매핑 (필수)
```

### 옵션 2 — 환경변수로 임의 위치 지정

```bash
export KOSPI_DATA_DIR=/path/to/your/data
streamlit run app.py
```

지정한 디렉토리 안에 동일한 `processed/v5/`와 `_meta/` 구조가 있어야 합니다.

## 실행

```bash
streamlit run app.py --server.port 8501
```

브라우저에서 `http://localhost:8501` 자동 오픈. 좌측 사이드바에 페이지 5개가 표시됩니다.

## 개발 메모

- 데이터 로딩은 `@st.cache_data`로 캐시 — 페이지 전환 시 재로딩 없음
- 차트는 모두 Plotly (인터랙티브)
- 풀 parquet은 약 338MB — GitHub 단일 파일 한도(100MB) 초과로 LFS 없이는 commit 불가

## 라이선스

내부 분석용.
