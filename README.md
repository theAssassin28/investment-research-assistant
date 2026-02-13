# Investment Research Assistant

A web-based tool that generates comprehensive fundamental analysis reports for stocks using free public data from Yahoo Finance.

**This tool is for educational and research purposes only. It does NOT constitute financial advice.**

## Features

- Analyze 1-3 stock tickers simultaneously
- 4-stage analysis pipeline: Screening, Fundamentals, Valuation, Risk
- Executive summary and investment thesis generation
- Strengths/weaknesses assessment
- Valuation comparison against sector benchmarks
- Risk profiling (business, financial, market)
- Graceful error handling with partial results

## Tech Stack

- **Backend**: Python, FastAPI, yfinance, pandas
- **Frontend**: React, TypeScript, Vite

## Quick Start

### Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

The API will be available at http://localhost:8000 (Swagger docs at /docs).

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The app will be available at http://localhost:5173 with API calls proxied to the backend.

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /api/analyze | Analyze 1-3 tickers |
| GET | /api/validate/{ticker} | Check if ticker exists |
| GET | /api/health | Health check |

## Disclaimer

This tool generates reports using publicly available data and algorithmic analysis. It is intended for educational and research purposes only and does NOT constitute financial advice or investment recommendations.
