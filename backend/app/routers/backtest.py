import csv
import io
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import BacktestRequest, BacktestResponse
from app.backtest_engine import run_backtest

router = APIRouter(prefix="/api/backtest", tags=["backtest"])

results_cache: dict = {}


@router.post("/run", response_model=BacktestResponse)
def run(config: BacktestRequest, db: Session = Depends(get_db)):
    result = run_backtest(config, db)
    results_cache[result.backtest_id] = result
    return result


@router.get("/{backtest_id}/export")
def export_csv(backtest_id: str):
    if backtest_id not in results_cache:
        raise HTTPException(status_code=404, detail="Backtest not found")

    result = results_cache[backtest_id]
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Stocks", "Weights (%)", "Period Return (%)", "Portfolio Value (INR)"])

    for entry in result.portfolio_log:
        writer.writerow([
            entry["date"],
            ", ".join(s.replace(".NS", "") for s in entry["stocks"]),
            ", ".join(str(w) for w in entry["weights"]),
            entry["period_return"],
            entry["portfolio_value"],
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=backtest_{backtest_id[:8]}.csv"},
    )
