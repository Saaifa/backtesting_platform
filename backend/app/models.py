from sqlalchemy import Column, Integer, String, Float, Date, Index
from app.database import Base


class Stock(Base):
    __tablename__ = "stocks"

    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String, unique=True, index=True)
    company_name = Column(String)
    sector = Column(String)
    industry = Column(String)


class StockPrice(Base):
    __tablename__ = "stock_prices"

    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String, index=True)
    date = Column(Date, index=True)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Float)
    adj_close = Column(Float)

    __table_args__ = (
        Index("ix_prices_ticker_date", "ticker", "date"),
    )


class Fundamental(Base):
    __tablename__ = "fundamentals"

    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String, index=True)
    period = Column(Date, index=True)
    market_cap = Column(Float)
    pe_ratio = Column(Float)
    pb_ratio = Column(Float)
    roe = Column(Float)
    roce = Column(Float)
    pat = Column(Float)
    revenue = Column(Float)
    debt_to_equity = Column(Float)
    current_ratio = Column(Float)
    eps = Column(Float)
    dividend_yield = Column(Float)

    __table_args__ = (
        Index("ix_fund_ticker_period", "ticker", "period"),
    )
