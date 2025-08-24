from collections import defaultdict, deque
from typing import Deque, Dict, List, Tuple
from app.models import Order, ExecutionReport, Side
from datetime import datetime
import uuid

maker_fee_rate = 0.0005
taker_fee_rate = 0.001

class OrderBook:
    def __init__(self, symbol: str):
        self.symbol = symbol
        self.bids: Dict[float, Deque[Order]] = defaultdict(deque)
        self.asks: Dict[float, Deque[Order]] = defaultdict(deque)

    def add_order(self, order: Order) -> List[ExecutionReport]:
        executions: List[ExecutionReport] = []
        try:
            if order.side == Side.buy:
                executions = self._match_order(order, self.asks, reverse=False)
                if order.quantity > 0:
                    if order.order_type == "ioc":
                        return executions
                    elif order.order_type == "fok":
                        if executions:
                            self._rollback(executions)
                        return []
                    elif order.order_type == "limit":
                        self.bids[order.price].append(order)
            else:
                executions = self._match_order(order, self.bids, reverse=True)
                if order.quantity > 0:
                    if order.order_type == "ioc":
                        return executions
                    elif order.order_type == "fok":
                        if executions:
                            self._rollback(executions)
                        return []
                    elif order.order_type == "limit":
                        self.asks[order.price].append(order)
            return executions
        except Exception as e:
            print(f"[OrderBook Error] {str(e)}")
            return []

    def _match_order(self, incoming: Order, opposite_book: Dict[float, Deque[Order]], reverse: bool) -> List[ExecutionReport]:
        executions: List[ExecutionReport] = []
        price_levels = sorted(opposite_book.keys(), reverse=reverse)

        for price in price_levels:
            if incoming.quantity <= 0:
                break

            if incoming.order_type != "market":
                if (incoming.side == Side.buy and price > incoming.price) or (incoming.side == Side.sell and price < incoming.price):
                    break

            while opposite_book[price] and incoming.quantity > 0:
                resting = opposite_book[price][0]
                executed_qty = min(incoming.quantity, resting.quantity)
                incoming.quantity -= executed_qty
                resting.quantity -= executed_qty

                executions.append(
                    ExecutionReport(
                        trade_id=str(uuid.uuid4()),
                        timestamp=datetime.utcnow(),
                        symbol=self.symbol,
                        price=price,
                        quantity=executed_qty,
                        aggressor_side=incoming.side,
                        maker_order_id=resting.order_id,
                        taker_order_id=incoming.order_id,
                        maker_fee=executed_qty * price * maker_fee_rate,
                        taker_fee=executed_qty * price * taker_fee_rate,
                    )
                )

                if resting.quantity == 0:
                    opposite_book[price].popleft()

            if not opposite_book[price]:
                del opposite_book[price]

        return executions

    def get_bbo(self) -> Tuple[float, float]:
        best_bid = max(self.bids.keys(), default=0)
        best_ask = min(self.asks.keys(), default=0)
        return best_bid, best_ask

    def _rollback(self, executions: List[ExecutionReport]) -> None:
        try:
            for exec_report in executions:
                print(f"[TRADE] Executed: {exec_report}")

                price = exec_report.price
                qty = exec_report.quantity

                if exec_report.aggressor_side == Side.buy:
                    if price not in self.asks:
                        self.asks[price] = deque()
                    self.asks[price].appendleft(Order(
                        order_id=exec_report.maker_order_id,
                        symbol=self.symbol,
                        order_type="limit",
                        side=Side.sell,
                        quantity=qty,
                        price=price,
                        timestamp=datetime.utcnow(),
                    ))
                else:
                    if price not in self.bids:
                        self.bids[price] = deque()
                    self.bids[price].appendleft(Order(
                        order_id=exec_report.maker_order_id,
                        symbol=self.symbol,
                        order_type="limit",
                        side=Side.buy,
                        quantity=qty,
                        price=price,
                        timestamp=datetime.utcnow(),
                    ))
        except Exception as e:
            print(f"[Rollback Error] {str(e)}")
