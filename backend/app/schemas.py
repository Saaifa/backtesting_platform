from pydantic import BaseModel, Field
from typing import List, Literal
from datetime import date


class FilterConfig(BaseModel):
    market_cap_min: float = 1000
    market_cap_max: float = 500000
    roce_min: float = 0
    pat_positive: bool = True


class RankingConfig(BaseModel):
    metrics: List[str] = ["roe"]
    directions: List[str] = ["desc"]


class BacktestRequest(BaseModel):
    start_date: date
    end_date: date
    rebalance_frequency: Literal["monthly", "quarterly", "yearly"] = "quarterly"
    portfolio_size: int = Field(default=20, ge=1, le=50)
    initial_capital: float = Field(default=1000000, ge=10000)
    position_sizing: Literal["equal_weighted", "market_cap_weighted", "metric_weighted"] = "equal_weighted"
    filters: FilterConfig = FilterConfig()
    ranking: RankingConfig = RankingConfig()


class PerformanceSummary(BaseModel):
    cagr: float
    sharpe_ratio: float
    max_drawdown: float
    total_return: float
    final_value: float
    num_rebalances: int


class DataPoint(BaseModel):
    date: str
    value: float


class RebalanceEntry(BaseModel):
    date: str
    stocks: List[str]
    weights: List[float]
    period_return: float
    portfolio_value: float


class StockReturn(BaseModel):
    ticker: str
    company_name: str
    total_return: float
    times_selected: int


class BacktestResponse(BaseModel):
    backtest_id: str
    summary: PerformanceSummary
    equity_curve: List[DataPoint]
    drawdown_series: List[DataPoint]
    portfolio_log: List[RebalanceEntry]
    top_winners: List[StockReturn]
    top_losers: List[StockReturn]
