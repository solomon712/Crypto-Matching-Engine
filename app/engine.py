import threading
import queue
from typing import Dict, List
from app.orderbook import OrderBook
from app.models import Order, ExecutionReport, OrderBookSnapshot, Side
from app.pubsub import PubSub
from app.db import SessionLocal, OrderDB, ExecutionDB
from datetime import datetime
import asyncio

class MatchingEngine:
    def __init__(self, loop):   # TAKE LOOP AS PARAMETER
        self.books: Dict[str, OrderBook] = {}
        self.pubsub = PubSub()
        self.loop = loop
        self.stop_orders = []
        self.load_state()

        # Concurrency - Order Queue + Worker Thread
        self.order_queue = queue.Queue()
        self.running = True
        self.worker_thread = threading.Thread(target=self.matching_worker, daemon=True)
        self.worker_thread.start()

    def load_state(self):
        try:
            db = SessionLocal()
            orders = db.query(OrderDB).all()
            for o in orders:
                order_obj = Order(
                    order_id=o.order_id,
                    symbol=o.symbol,
                    order_type=o.order_type,
                    side=o.side,
                    quantity=o.quantity,
                    price=o.price,
                    timestamp=o.timestamp,
                )
                if o.symbol not in self.books:
                    self.books[o.symbol] = OrderBook(o.symbol)
                book = self.books[o.symbol]
                if order_obj.side == Side.buy:
                    book.bids[order_obj.price].append(order_obj)
                else:
                    book.asks[order_obj.price].append(order_obj)
            db.close()
        except Exception as e:
            print(f"[MatchingEngine Error] Failed to load state: {str(e)}")

    def submit_order(self, order: Order) -> None:
        self.order_queue.put(order)

    def matching_worker(self):
        while self.running:
            try:
                order = self.order_queue.get(timeout=1)
                self.process_order(order)
            except queue.Empty:
                continue

    def process_order(self, order: Order):
        if order.symbol not in self.books:
            self.books[order.symbol] = OrderBook(order.symbol)

        book = self.books[order.symbol]
        executions = book.add_order(order)

        if order.quantity > 0 and order.order_type == "limit":
            db = SessionLocal()
            db.add(OrderDB(
                order_id=order.order_id,
                symbol=order.symbol,
                order_type=order.order_type,
                side=order.side,
                quantity=order.quantity,
                price=order.price,
                timestamp=order.timestamp,
            ))
            db.commit()
            db.close()

        db = SessionLocal()
        for exec_report in executions:
            print(f"[TRADE] Executed: {exec_report}")

            db.add(ExecutionDB(
                trade_id=exec_report.trade_id,
                timestamp=exec_report.timestamp,
                symbol=exec_report.symbol,
                price=exec_report.price,
                quantity=exec_report.quantity,
                aggressor_side=exec_report.aggressor_side,
                maker_order_id=exec_report.maker_order_id,
                taker_order_id=exec_report.taker_order_id,
                maker_fee=exec_report.maker_fee,
                taker_fee=exec_report.taker_fee,
            ))
        db.commit()
        db.close()

        bids = sorted(book.bids.items(), reverse=True)[:10]
        asks = sorted(book.asks.items())[:10]
        snapshot = OrderBookSnapshot(
            timestamp=datetime.utcnow(),
            symbol=order.symbol,
            bids=[[p, sum(o.quantity for o in orders)] for p, orders in bids],
            asks=[[p, sum(o.quantity for o in orders)] for p, orders in asks],
        )

        # ✅ USE self.loop DIRECTLY
        asyncio.run_coroutine_threadsafe(self.pubsub.publish_market_data(snapshot), self.loop)
        for trade in executions:
            asyncio.run_coroutine_threadsafe(self.pubsub.publish_trade(trade), self.loop)
            self.check_triggers(trade)

    def check_triggers(self, latest_trade: ExecutionReport):
        triggered = []
        for order in self.stop_orders:
            if order.side == Side.sell and latest_trade.price <= order.trigger_price:
                triggered.append(order)
            elif order.side == Side.buy and latest_trade.price >= order.trigger_price:
                triggered.append(order)

        for order in triggered:
            self.stop_orders.remove(order)
            if order.post_trigger_order_type == "market":
                new_order = Order(
                    symbol=order.symbol,
                    order_type="market",
                    side=order.side,
                    quantity=order.quantity,
                )
                self.submit_order(new_order)
            elif order.post_trigger_order_type == "limit":
                new_order = Order(
                    symbol=order.symbol,
                    order_type="limit",
                    side=order.side,
                    quantity=order.quantity,
                    price=order.post_trigger_price,
                )
                self.submit_order(new_order)

    def get_bbo(self, symbol: str):
        if symbol in self.books:
            return self.books[symbol].get_bbo()
        return (0, 0)
