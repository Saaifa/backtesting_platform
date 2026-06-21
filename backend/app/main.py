from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, Base
from app.routers import stocks, backtest

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Backtesting Platform API",
    description="Indian equity strategy backtesting",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(stocks.router)
app.include_router(backtest.router)


@app.get("/health")
def health():
    return {"status": "ok"}
