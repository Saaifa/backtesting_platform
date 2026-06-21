"""
Run this ONCE to download all stock data into PostgreSQL.
Takes about 10-15 minutes.

Usage:
  cd backend
  source venv/bin/activate
  python seed_data.py
"""
import sys
import os
import time

sys.path.insert(0, os.path.dirname(__file__))

from app.database import engine, SessionLocal, Base
from app.models import Stock, StockPrice, Fundamental
from app.data_fetcher import INDIAN_STOCKS, fetch_and_store_stock

Base.metadata.create_all(bind=engine)
print(f"Tables ready. Starting download of {len(INDIAN_STOCKS)} stocks...\n")

db = SessionLocal()
failed = []

for i, ticker in enumerate(INDIAN_STOCKS, 1):
    print(f"[{i}/{len(INDIAN_STOCKS)}]", end=" ")
    try:
        fetch_and_store_stock(ticker, db)
    except Exception as e:
        failed.append(ticker)
        print(f"  ERROR: {e}")
    time.sleep(0.3)  # Avoid rate limiting

db.close()

print(f"\nDone! {len(INDIAN_STOCKS) - len(failed)} stocks saved.")
if failed:
    print(f"Failed: {failed}")
