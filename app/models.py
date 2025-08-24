from pydantic import BaseModel
from typing import Optional, List
from enum import Enum
from datetime import datetime

class OrderType(str, Enum):
    market = "market"
    limit = "limit"
    ioc = "ioc"
    fok = "fok"

class Side(str, Enum):
    buy = "buy"
    sell = "sell"

class Order(BaseModel):
    order_id: Optional[str] = None
    symbol: str
    order_type: str  # market, limit, ioc, fok, stop_loss, stop_limit, take_profit
    side: Side
    quantity: float
    price: Optional[float] = None
    trigger_price: Optional[float] = None
    post_trigger_order_type: Optional[str] = None
    post_trigger_price: Optional[float] = None
    timestamp: Optional[datetime] = None
    
class ExecutionReport(BaseModel):
    trade_id: str
    timestamp: datetime
    symbol: str
    price: float
    quantity: float
    aggressor_side: Side
    maker_order_id: str
    taker_order_id: str
    maker_fee: float = 0
    taker_fee: float = 0


class OrderBookSnapshot(BaseModel):
    timestamp: datetime
    symbol: str
    asks: List[List[float]]
    bids: List[List[float]]
