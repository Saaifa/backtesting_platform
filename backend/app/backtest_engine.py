import uuid
import numpy as np
import pandas as pd
from datetime import date
from dateutil.relativedelta import relativedelta
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models import StockPrice, Fundamental
from app.schemas import BacktestRequest, BacktestResponse


def get_rebalance_dates(start: date, end: date, frequency: str):
    dates = []
    current = start
    while current < end:
        dates.append(current)
        if frequency == "monthly":
            current += relativedelta(months=1)
        elif frequency == "quarterly":
            current += relativedelta(months=3)
        else:
            current += relativedelta(years=1)
    return dates


def get_filtered_and_ranked_stocks(db: Session, rebalance_date: date, filters, ranking, portfolio_size: int):
    # Get latest fundamentals per ticker (we store a snapshot so use whatever is available)
    subq = (
        db.query(Fundamental.ticker, func.max(Fundamental.period).label("max_period"))
        .group_by(Fundamental.ticker)
        .subquery()
    )

    fundamentals = (
        db.query(Fundamental)
        .join(subq, (Fundamental.ticker == subq.c.ticker) & (Fundamental.period == subq.c.max_period))
        .all()
    )

    if not fundamentals:
        return pd.DataFrame()

    df = pd.DataFrame([{
        "ticker": f.ticker,
        "market_cap": f.market_cap or 0,
        "pe_ratio": f.pe_ratio or 0,
        "pb_ratio": f.pb_ratio or 0,
        "roe": f.roe or 0,
        "roce": f.roce or 0,
        "pat": f.pat or 0,
        "revenue": f.revenue or 0,
        "debt_to_equity": f.debt_to_equity or 0,
        "eps": f.eps or 0,
    } for f in fundamentals])

    # Apply filters
    df = df[df["market_cap"] >= filters.market_cap_min]
    df = df[df["market_cap"] <= filters.market_cap_max]
    if filters.roce_min > 0:
        df = df[df["roce"] >= filters.roce_min]
    if filters.pat_positive:
        df = df[df["pat"] > 0]

    if df.empty:
        return df

    # Rank
    for metric, direction in zip(ranking.metrics, ranking.directions):
        if metric in df.columns:
            df[f"rank_{metric}"] = df[metric].rank(ascending=(direction == "asc"))

    rank_cols = [c for c in df.columns if c.startswith("rank_")]
    if rank_cols:
        df["composite_rank"] = df[rank_cols].mean(axis=1)
        df = df.sort_values("composite_rank")

    return df.head(portfolio_size).reset_index(drop=True)


def calculate_weights(df: pd.DataFrame, sizing: str, metric: str = "roe") -> dict:
    n = len(df)
    if n == 0:
        return {}

    if sizing == "equal_weighted":
        return {row["ticker"]: 1.0 / n for _, row in df.iterrows()}

    if sizing == "market_cap_weighted":
        total = df["market_cap"].sum()
        if total == 0:
            return {row["ticker"]: 1.0 / n for _, row in df.iterrows()}
        return {row["ticker"]: row["market_cap"] / total for _, row in df.iterrows()}

    if sizing == "metric_weighted":
        col = metric if metric in df.columns else "roe"
        vals = df[col].clip(lower=0)
        total = vals.sum()
        if total == 0:
            return {row["ticker"]: 1.0 / n for _, row in df.iterrows()}
        return {df.iloc[i]["ticker"]: float(vals.iloc[i]) / total for i in range(n)}

    return {row["ticker"]: 1.0 / n for _, row in df.iterrows()}


def get_price(db: Session, ticker: str, target_date: date, direction: str = "after"):
    if direction == "after":
        row = (db.query(StockPrice)
               .filter(StockPrice.ticker == ticker, StockPrice.date >= target_date)
               .order_by(StockPrice.date.asc()).first())
    else:
        row = (db.query(StockPrice)
               .filter(StockPrice.ticker == ticker, StockPrice.date <= target_date)
               .order_by(StockPrice.date.desc()).first())
    return row.close if row and row.close else None


def calculate_cagr(initial: float, final: float, years: float) -> float:
    if years <= 0 or initial <= 0:
        return 0.0
    return ((final / initial) ** (1.0 / years) - 1) * 100


def calculate_sharpe(returns: list, periods_per_year: int = 4) -> float:
    if len(returns) < 2:
        return 0.0
    arr = np.array(returns)
    rf = 0.065 / periods_per_year
    excess = arr - rf
    std = excess.std()
    if std == 0:
        return 0.0
    return float((excess.mean() / std) * np.sqrt(periods_per_year))


def calculate_max_drawdown(equity_curve: list) -> float:
    values = np.array([p["value"] for p in equity_curve])
    peak = np.maximum.accumulate(values)
    drawdown = (values - peak) / np.where(peak == 0, 1, peak)
    return float(drawdown.min() * 100)


def calculate_drawdown_series(equity_curve: list) -> list:
    peak = equity_curve[0]["value"]
    result = []
    for point in equity_curve:
        peak = max(peak, point["value"])
        dd = (point["value"] - peak) / peak * 100 if peak > 0 else 0
        result.append({"date": point["date"], "value": round(dd, 2)})
    return result


def run_backtest(config: BacktestRequest, db: Session) -> BacktestResponse:
    rebalance_dates = get_rebalance_dates(config.start_date, config.end_date, config.rebalance_frequency)
    periods_per_year = {"monthly": 12, "quarterly": 4, "yearly": 1}.get(config.rebalance_frequency, 4)

    portfolio_value = config.initial_capital
    equity_curve = [{"date": str(config.start_date), "value": portfolio_value}]
    portfolio_log = []
    period_returns = []
    stock_tracker: dict = {}

    for i, rebalance_date in enumerate(rebalance_dates):
        next_date = rebalance_dates[i + 1] if i + 1 < len(rebalance_dates) else config.end_date

        selected = get_filtered_and_ranked_stocks(
            db, rebalance_date, config.filters, config.ranking, config.portfolio_size
        )

        if selected.empty:
            equity_curve.append({"date": str(next_date), "value": round(portfolio_value, 2)})
            continue

        weights = calculate_weights(selected, config.position_sizing, config.ranking.metrics[0])
        tickers = selected["ticker"].tolist()

        # Calculate weighted portfolio return for this period
        period_return = 0.0
        for ticker in tickers:
            start_price = get_price(db, ticker, rebalance_date, "after")
            end_price = get_price(db, ticker, next_date, "before")
            if start_price and start_price > 0 and end_price:
                ret = (end_price - start_price) / start_price
                w = weights.get(ticker, 0)
                period_return += w * ret

                # Track per-stock returns for winners/losers
                stock_ret_pct = ret * 100
                name = selected[selected["ticker"] == ticker]["ticker"].values[0]
                if ticker not in stock_tracker:
                    stock_tracker[ticker] = {"total_return": stock_ret_pct, "times_selected": 1, "company_name": name}
                else:
                    stock_tracker[ticker]["total_return"] += stock_ret_pct
                    stock_tracker[ticker]["times_selected"] += 1

        portfolio_value *= (1 + period_return)
        period_returns.append(period_return)

        equity_curve.append({"date": str(next_date), "value": round(portfolio_value, 2)})
        portfolio_log.append({
            "date": str(rebalance_date),
            "stocks": tickers,
            "weights": [round(weights.get(t, 0) * 100, 2) for t in tickers],
            "period_return": round(period_return * 100, 2),
            "portfolio_value": round(portfolio_value, 2),
        })

    years = (config.end_date - config.start_date).days / 365.25
    cagr = calculate_cagr(config.initial_capital, portfolio_value, years)
    sharpe = calculate_sharpe(period_returns, periods_per_year)
    max_dd = calculate_max_drawdown(equity_curve)
    total_ret = ((portfolio_value - config.initial_capital) / config.initial_capital) * 100
    drawdown_series = calculate_drawdown_series(equity_curve)

    sorted_stocks = sorted(stock_tracker.items(), key=lambda x: x[1]["total_return"], reverse=True)
    winners = [{"ticker": k, "company_name": v["company_name"], "total_return": round(v["total_return"], 2), "times_selected": v["times_selected"]} for k, v in sorted_stocks[:10]]
    losers = [{"ticker": k, "company_name": v["company_name"], "total_return": round(v["total_return"], 2), "times_selected": v["times_selected"]} for k, v in sorted_stocks[-10:][::-1]]

    return BacktestResponse(
        backtest_id=str(uuid.uuid4()),
        summary={"cagr": round(cagr, 2), "sharpe_ratio": round(sharpe, 2), "max_drawdown": round(max_dd, 2), "total_return": round(total_ret, 2), "final_value": round(portfolio_value, 2), "num_rebalances": len(portfolio_log)},
        equity_curve=equity_curve,
        drawdown_series=drawdown_series,
        portfolio_log=portfolio_log,
        top_winners=winners,
        top_losers=losers,
    )
