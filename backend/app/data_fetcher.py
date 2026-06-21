import time
import yfinance as yf
from datetime import date as dt_date
from sqlalchemy.orm import Session
from app.models import Stock, StockPrice, Fundamental

INDIAN_STOCKS = [
    # Large Cap IT
    "TCS.NS", "INFY.NS", "WIPRO.NS", "HCLTECH.NS", "TECHM.NS",
    "PERSISTENT.NS", "COFORGE.NS", "MPHASIS.NS",
    # Banks / Finance
    "HDFCBANK.NS", "ICICIBANK.NS", "KOTAKBANK.NS", "SBIN.NS", "AXISBANK.NS",
    "BAJFINANCE.NS", "BAJAJFINSV.NS", "MUTHOOTFIN.NS", "CHOLAFIN.NS",
    # Consumer / FMCG
    "HINDUNILVR.NS", "ITC.NS", "NESTLEIND.NS", "BRITANNIA.NS", "DABUR.NS",
    "MARICO.NS", "EMAMILTD.NS", "GODREJCP.NS", "COLPAL.NS",
    # Pharma
    "SUNPHARMA.NS", "DRREDDY.NS", "CIPLA.NS", "AUROPHARMA.NS", "LUPIN.NS",
    "DIVISLAB.NS", "BIOCON.NS", "ALKEM.NS", "TORNTPHARM.NS",
    # Industrial / Conglomerate
    "RELIANCE.NS", "LT.NS", "GRASIM.NS", "ULTRACEMCO.NS", "SHREECEM.NS",
    "BHARTIARTL.NS", "ADANIPORTS.NS",
    # Auto
    "MARUTI.NS", "BAJAJ-AUTO.NS", "HEROMOTOCO.NS", "EICHERMOT.NS",
    "TATAMOTORS.NS", "M&M.NS", "BOSCHLTD.NS", "BALKRISIND.NS",
    # Consumer Durables / Electricals
    "TITAN.NS", "HAVELLS.NS", "VOLTAS.NS", "CROMPTON.NS", "POLYCAB.NS",
    "DIXON.NS",
    # Energy / Power
    "POWERGRID.NS", "NTPC.NS", "TATAPOWER.NS", "ONGC.NS", "BPCL.NS",
    "IOC.NS", "COALINDIA.NS",
    # Metals
    "JSWSTEEL.NS", "TATASTEEL.NS", "HINDALCO.NS", "VEDL.NS", "SAIL.NS",
    "NMDC.NS",
    # Specialty Chemicals
    "PIDILITIND.NS", "PIIND.NS", "ASTRAL.NS",
    # Retail / Paint / Consumer
    "DMART.NS", "TRENT.NS", "PAGEIND.NS", "ASIANPAINT.NS", "BERGERPAINTS.NS",
    # Healthcare
    "APOLLOHOSP.NS", "FORTIS.NS", "MAXHEALTH.NS", "METROPOLIS.NS", "LALPATHLAB.NS",
    # Capital Markets
    "CDSL.NS", "CAMS.NS", "ANGELONE.NS",
    # New Age
    "ZOMATO.NS", "IRCTC.NS",
    # Mid Cap
    "SCHAEFFLER.NS", "SUPREMEIND.NS", "APLAPOLLO.NS", "INDHOTEL.NS",
    "KPRMILL.NS", "HAPPSTMNDS.NS", "JKCEMENT.NS", "TORNTPOWER.NS",
    "CESC.NS", "BLUESTARCO.NS",
]


def fetch_and_store_stock(ticker: str, db: Session, start: str = "2018-01-01"):
    print(f"  Fetching {ticker}...", end=" ", flush=True)
    try:
        yt = yf.Ticker(ticker)
        info = yt.info

        # Save stock info
        existing = db.query(Stock).filter(Stock.ticker == ticker).first()
        if not existing:
            db.add(Stock(
                ticker=ticker,
                company_name=info.get("longName", ticker),
                sector=info.get("sector", "Unknown"),
                industry=info.get("industry", "Unknown"),
            ))

        # Save daily prices
        hist = yt.history(start=start, auto_adjust=True)
        if hist.empty:
            print("no price data")
            return

        db.query(StockPrice).filter(StockPrice.ticker == ticker).delete()
        db.bulk_save_objects([
            StockPrice(
                ticker=ticker,
                date=idx.date(),
                open=float(row.get("Open", 0) or 0),
                high=float(row.get("High", 0) or 0),
                low=float(row.get("Low", 0) or 0),
                close=float(row.get("Close", 0) or 0),
                volume=float(row.get("Volume", 0) or 0),
                adj_close=float(row.get("Close", 0) or 0),
            )
            for idx, row in hist.iterrows()
        ])

        # Save fundamentals snapshot
        today = dt_date.today()
        if not db.query(Fundamental).filter(Fundamental.ticker == ticker, Fundamental.period == today).first():
            market_cap_cr = (info.get("marketCap") or 0) / 1e7
            roe_raw = info.get("returnOnEquity")
            db.add(Fundamental(
                ticker=ticker,
                period=today,
                market_cap=market_cap_cr,
                pe_ratio=info.get("trailingPE"),
                pb_ratio=info.get("priceToBook"),
                roe=(roe_raw * 100) if roe_raw else None,
                roce=None,
                pat=(info.get("netIncomeToCommon") or 0) / 1e7,
                revenue=(info.get("totalRevenue") or 0) / 1e7,
                debt_to_equity=info.get("debtToEquity"),
                current_ratio=info.get("currentRatio"),
                eps=info.get("trailingEps"),
                dividend_yield=(info.get("dividendYield") or 0) * 100,
            ))

        db.commit()
        print("done")

    except Exception as e:
        db.rollback()
        print(f"failed — {e}")
