from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import JSONResponse
from app.models import Order, ExecutionReport, OrderBookSnapshot
from app.db import ExecutionDB, SessionLocal
from app.engine import MatchingEngine
from app.db import init_db
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from pydantic import ValidationError
from datetime import datetime
import uuid
from typing import List
import asyncio

# Initialize database (create tables if not exist)
init_db()

# Instantiate FastAPI app & Matching Engine
app = FastAPI()

# Use asyncio loop properly
loop = asyncio.get_event_loop()
engine = MatchingEngine(loop=loop)

# Exception Handlers

@app.exception_handler(ValidationError)
async def validation_exception_handler(request, exc: ValidationError):
    return JSONResponse(status_code=422, content={"detail": exc.errors()})

@app.exception_handler(IntegrityError)
async def db_integrity_exception_handler(request, exc: IntegrityError):
    return JSONResponse(status_code=400, content={"detail": "Database integrity error", "error": str(exc)})

@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request, exc: SQLAlchemyError):
    return JSONResponse(status_code=500, content={"detail": "Database error", "error": str(exc)})

@app.exception_handler(Exception)
async def generic_exception_handler(request, exc: Exception):
    return JSONResponse(status_code=500, content={"detail": "Internal server error", "error": str(exc)})

# REST Endpoints

@app.post("/submit_order")
async def submit_order(order: Order):
    order.timestamp = datetime.utcnow()
    if not order.order_id:
        order.order_id = str(uuid.uuid4())

    engine.submit_order(order)
    return {"status": "Order accepted", "order_id": order.order_id}

@app.get("/bbo/{symbol}")
def get_bbo(symbol: str):
    try:
        best_bid, best_ask = engine.get_bbo(symbol)
        return {"symbol": symbol, "best_bid": best_bid, "best_ask": best_ask}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# WebSocket for market data
@app.websocket("/ws/market_data")
async def market_data_websocket(websocket: WebSocket):
    await websocket.accept()

    async def push_update(snapshot: OrderBookSnapshot):
        await websocket.send_text(snapshot.json())

    engine.pubsub.subscribe_market_data(push_update)

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.close(code=1011)

# WebSocket for trade feed
@app.websocket("/ws/trade_feed")
async def trade_feed_websocket(websocket: WebSocket):
    await websocket.accept()

    async def push_trade(trade: ExecutionReport):
        await websocket.send_text(trade.json())

    engine.pubsub.subscribe_trades(push_trade)

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.close(code=1011)

@app.get("/total_fees")
def get_total_fees():
    db = SessionLocal()
    try:
        maker_total = db.query(func.sum(ExecutionDB.maker_fee)).scalar() or 0
        taker_total = db.query(func.sum(ExecutionDB.taker_fee)).scalar() or 0
        return {"maker_fees": maker_total, "taker_fees": taker_total, "total_fees": maker_total + taker_total}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()
