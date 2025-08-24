from typing import List, Callable, Awaitable
from app.models import ExecutionReport, OrderBookSnapshot
import asyncio

class PubSub:
    def __init__(self):
        self.market_data_subscribers: List[Callable[[OrderBookSnapshot], Awaitable[None]]] = []
        self.trade_subscribers: List[Callable[[ExecutionReport], Awaitable[None]]] = []

    def subscribe_market_data(self, callback: Callable[[OrderBookSnapshot], Awaitable[None]]):
        self.market_data_subscribers.append(callback)

    def subscribe_trades(self, callback: Callable[[ExecutionReport], Awaitable[None]]):
        self.trade_subscribers.append(callback)

    async def publish_market_data(self, snapshot: OrderBookSnapshot):
        for callback in self.market_data_subscribers:
            try:
                await callback(snapshot)
            except Exception as e:
                print(f"[PubSub Error] {str(e)}")

    async def publish_trade(self, trade: ExecutionReport):
        for callback in self.trade_subscribers:
            try:
                await callback(trade)
            except Exception as e:
                print(f"[PubSub Error] {str(e)}")
