# BacktestLab — Indian Equity Backtesting Platform

Test custom fundamental strategies on real historical data of 97 Indian NSE-listed stocks.
Define filters, ranking logic, and position sizing — see how your portfolio would have performed.

---

## What It Does

- Pick stocks based on filters (Market Cap, ROCE, PAT profitability)
- Rank them by metrics (ROE, ROCE, P/E, P/B, PAT)
- Simulate rebalancing monthly / quarterly / yearly
- View equity curve, drawdown chart, CAGR, Sharpe Ratio, Max Drawdown
- See top winners & losers, full rebalance log
- Export results as CSV

---

## Tech Stack

| Layer | Tech |
|-------|------|
| Frontend | Next.js 16 + Tailwind CSS + Recharts |
| Backend | Python 3.12 + FastAPI |
| Database | PostgreSQL |
| Data Source | Yahoo Finance via `yfinance` |

---

## Project Structure

```
stocks/
├── backend/
│   ├── app/
│   │   ├── main.py              ← FastAPI entry point
│   │   ├── database.py          ← PostgreSQL connection
│   │   ├── models.py            ← DB table definitions
│   │   ├── schemas.py           ← Request/response shapes
│   │   ├── data_fetcher.py      ← Yahoo Finance downloader
│   │   ├── backtest_engine.py   ← Core backtest logic
│   │   └── routers/
│   │       ├── stocks.py        ← GET /api/stocks
│   │       └── backtest.py      ← POST /api/backtest/run
│   ├── seed_data.py             ← One-time data download script
│   ├── requirements.txt
│   └── .env                     ← DB credentials (not committed)
└── frontend/
    └── src/
        ├── app/
        │   ├── page.tsx          ← Landing page
        │   └── backtest/
        │       └── page.tsx      ← Main backtest page
        ├── components/           ← All UI components
        ├── hooks/useBacktest.ts  ← Backtest state management
        └── lib/
            ├── api.ts            ← Backend API calls
            └── types.ts          ← TypeScript types
```

---

## Local Setup Guide

### Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL (running locally)

---

### Step 1 — Clone the repo

```bash
git clone <your-repo-url>
cd stocks
```

---

### Step 2 — PostgreSQL Setup

Make sure PostgreSQL is running, then create the database:

```bash
psql postgres -c "CREATE DATABASE backtesting_db;"
```

> If you're on Mac with Postgres.app, open the app first to start the server.

---

### Step 3 — Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate        # Mac/Linux
# venv\Scripts\activate         # Windows

# Install dependencies
pip install -r requirements.txt

# Create your .env file (see .env.example below)
cp .env.example .env
# Edit .env and set your DATABASE_URL
```

**`.env` file** — create this inside the `backend/` folder:

```
DATABASE_URL=postgresql://<your-postgres-username>@localhost:5432/backtesting_db
```

> On Mac, your postgres username is usually your macOS username (run `whoami` to check).
> If you set a password: `postgresql://username:password@localhost:5432/backtesting_db`

---

### Step 4 — Download Stock Data (one time, ~15 minutes)

This downloads 97 Indian NSE stocks from Yahoo Finance and stores them in PostgreSQL.

```bash
# Make sure you're in backend/ with venv active
source venv/bin/activate
python seed_data.py
```

You should see output like:
```
[1/97]  Fetching TCS.NS... done
[2/97]  Fetching INFY.NS... done
...
Done! 97 stocks saved.
```

---

### Step 5 — Start the Backend

```bash
# In the backend/ folder with venv active
source venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

Backend runs at: http://localhost:8000
Interactive API docs: http://localhost:8000/docs

---

### Step 6 — Start the Frontend

Open a new terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at: http://localhost:3000

---

## Using the App

1. Go to http://localhost:3000
2. Click **Start Backtesting**
3. Configure your strategy:
   - Set date range (e.g. 2019 → 2024)
   - Choose rebalance frequency (Quarterly recommended)
   - Set portfolio size (e.g. 15 stocks)
   - Set filters — Min/Max Market Cap, ROCE threshold, PAT profitability
   - Choose ranking metric (ROE, ROCE, P/E, etc.)
   - Choose position sizing method
4. Click **Run Backtest**
5. View results — equity curve, drawdown, metrics, winners/losers, rebalance log
6. Export as CSV if needed

---

## API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/health` | Server health check |
| GET | `/api/stocks` | List all stocks in DB |
| POST | `/api/backtest/run` | Run a backtest |
| GET | `/api/backtest/{id}/export` | Download results as CSV |
| GET | `/docs` | Swagger UI (interactive API docs) |

### Example Backtest Request

```bash
curl -X POST http://localhost:8000/api/backtest/run \
  -H "Content-Type: application/json" \
  -d '{
    "start_date": "2019-01-01",
    "end_date": "2024-01-01",
    "rebalance_frequency": "quarterly",
    "portfolio_size": 15,
    "initial_capital": 1000000,
    "position_sizing": "equal_weighted",
    "filters": {
      "market_cap_min": 1000,
      "market_cap_max": 500000,
      "roce_min": 0,
      "pat_positive": true
    },
    "ranking": {
      "metrics": ["roe"],
      "directions": ["desc"]
    }
  }'
```

---

## Database

3 tables in `backtesting_db`:

| Table | Rows | Description |
|-------|------|-------------|
| `stocks` | 97 | Company info — ticker, name, sector |
| `stock_prices` | ~1,92,902 | Daily OHLCV data from 2018 |
| `fundamentals` | 94 | Snapshot of financials — P/E, ROE, ROCE, PAT, Market Cap |

To inspect:
```bash
psql -d backtesting_db -c "SELECT ticker, company_name, sector FROM stocks LIMIT 10;"
psql -d backtesting_db -c "SELECT COUNT(*) FROM stock_prices;"
```

---

## .env.example

```
DATABASE_URL=postgresql://<username>@localhost:5432/backtesting_db
```
