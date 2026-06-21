from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Stock

router = APIRouter(prefix="/api/stocks", tags=["stocks"])


@router.get("/")
def list_stocks(db: Session = Depends(get_db)):
    stocks = db.query(Stock).all()
    return [{"ticker": s.ticker, "name": s.company_name, "sector": s.sector} for s in stocks]
