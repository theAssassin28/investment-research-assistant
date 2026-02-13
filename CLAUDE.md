# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Investment Research Assistant — a full-stack web app that generates fundamental analysis reports for stocks using Yahoo Finance data (via yfinance). Educational/research use only.

## Commands

### Backend (Python/FastAPI)
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload          # starts on http://localhost:8000
```
Swagger docs available at http://localhost:8000/docs

### Frontend (React/TypeScript/Vite)
```bash
cd frontend
npm install
npm run dev                        # starts on http://localhost:5173
npm run build                      # tsc -b && vite build
```

The Vite dev server proxies `/api` requests to `localhost:8000`. Both servers must be running for full functionality.

### No test or lint configuration exists in this project.

## Architecture

**Three-tier: React frontend → FastAPI backend → Yahoo Finance (yfinance)**

### Backend (`backend/`)

- **`main.py`** — FastAPI app init, CORS middleware (allows localhost:5173), mounts router at `/api`
- **`config.py`** — Financial thresholds, sector benchmark P/E and P/B ratios (18 sectors), risk scoring thresholds, disclaimer text
- **`api/routes.py`** — Three endpoints: `POST /api/analyze` (1-3 tickers, concurrent via ThreadPoolExecutor, 30s timeout per ticker), `GET /api/validate/{ticker}`, `GET /api/health`
- **`api/schemas.py`** — Pydantic models for all request/response types

**4-stage analysis pipeline** (each stage builds on prior results, orchestrated by `report_builder.py`):
1. **`analysis/screening.py`** — Basic metrics extraction (price, market cap, P/E, sector)
2. **`analysis/fundamentals.py`** — Revenue growth, margins, ROE/ROA, leverage, cash flow; produces strengths/weaknesses
3. **`analysis/valuation.py`** — P/E and P/B vs sector benchmarks, PEG ratio, analyst targets; classifies as Undervalued/Fair/Overvalued
4. **`analysis/risk.py`** — Scores business, financial, and market risk (1-10 scale)

**`analysis/data_fetcher.py`** — Wraps yfinance with instance-level caching and lazy loading. Has fallback mechanisms (fast_info → info → partial_info).

### Frontend (`frontend/src/`)

- **`App.tsx`** — Root component, uses `useAnalysis` hook for state management
- **`hooks/useAnalysis.ts`** — Custom hook managing analysis data, loading, and error state
- **`api/client.ts`** — Fetch-based API client with 45-second AbortController timeout
- **`api/types.ts`** — TypeScript interfaces mirroring backend Pydantic models
- **`components/`** — Report sections: TickerInput, ReportView, ExecutiveSummary, MetricsTable, StrengthsWeaknesses, ValuationSnapshot, RiskProfile, InvestmentThesis, DataSources, Disclaimer, ErrorDisplay, LoadingSpinner

### Key Design Patterns

- Pipeline stages are sequential and each receives results from prior stages
- Backend processes multiple tickers concurrently (ThreadPoolExecutor, max 3 workers)
- Graceful degradation: partial results returned if some tickers fail
- Dual timeout: backend 30s per ticker, frontend 45s overall
- Type parity: Pydantic models and TypeScript interfaces are kept in sync manually (`schemas.py` ↔ `types.ts`)
