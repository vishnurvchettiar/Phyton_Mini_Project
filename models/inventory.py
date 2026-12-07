"""Inventory & market data structures manager (dict, list, set, stack, queue)."""

from collections import deque
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
import math
import re


@dataclass
class DispatchOrder:
    """Represents a queued crop lot awaiting dispatch to a target market."""

    order_id: str
    crop_code: str
    market_name: str
    quantity_kg: float
    created_at: str

    def to_dict(self) -> dict:
        return asdict(self)


class CropInventoryManager:
    """Manages crop stock, market indexes, undo stack, and dispatch queue.

    Data structures used:
    - dict: `stock_by_crop` maps crop_code -> available quantity (kg);
            `price_index` maps crop_code -> list of MarketPriceRecord dicts.
    - set: `active_markets` & `available_crop_codes` track unique entities.
    - list (Stack / LIFO): `transaction_stack` tracks stock mutations for undo/audit.
    - deque (Queue / FIFO): `dispatch_queue` processes market shipments in FIFO order.
    """

    def __init__(self) -> None:
        self.stock_by_crop: dict[str, float] = {}
        self.price_index: dict[str, list[dict]] = {}
        self.active_markets: set[str] = set()
        self.available_crop_codes: set[str] = set()
        self.transaction_stack: list[dict] = []
        self.dispatch_queue: deque[DispatchOrder] = deque()

    def load_from_records(self, cultivations: list, market_prices: list) -> None:
        """Rebuild inventory stock and market lookup indexes from stored records."""
        self.stock_by_crop.clear()
        self.price_index.clear()
        self.active_markets.clear()
        self.available_crop_codes.clear()
        self.transaction_stack.clear()

        for rec in cultivations:
            code = rec.crop_code if hasattr(rec, "crop_code") else rec["crop_code"]
            qty = float(rec.yield_kg if hasattr(rec, "yield_kg") else rec["yield_kg"])
            self.add_stock(
                code, qty, note=f"Harvest sync ({getattr(rec, 'record_id', 'seed')})"
            )

        for price in market_prices:
            item = price.to_dict() if hasattr(price, "to_dict") else dict(price)
            code = item["crop_code"]
            self.price_index.setdefault(code, []).append(item)
            self.active_markets.add(item["market_name"])
            self.available_crop_codes.add(code)

    def add_stock(
        self, crop_code: str, quantity_kg: float, note: str = "Manual stock in"
    ) -> None:
        """Add crop quantity to inventory and push an audit entry onto the LIFO stack."""
        code = crop_code.strip().upper()
        if quantity_kg <= 0:
            raise ValueError("Stock quantity must be positive.")

        self.stock_by_crop[code] = round(
            self.stock_by_crop.get(code, 0.0) + quantity_kg, 2
        )
        self.available_crop_codes.add(code)
        self.transaction_stack.append(
            {
                "action": "ADD",
                "crop_code": code,
                "quantity_kg": round(quantity_kg, 2),
                "note": note,
                "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
            }
        )

    def undo_last_transaction(self) -> dict | None:
        """Pop the most recent stock mutation from the LIFO stack and revert it."""
        if not self.transaction_stack:
            return None

        last_tx = self.transaction_stack.pop()
        code = last_tx["crop_code"]
        qty = float(last_tx["quantity_kg"])
        if last_tx["action"] == "ADD":
            updated = max(0.0, round(self.stock_by_crop.get(code, 0.0) - qty, 2))
            self.stock_by_crop[code] = updated
            if updated == 0.0:
                self.available_crop_codes.discard(code)
        elif last_tx["action"] == "DISPATCH":
            self.stock_by_crop[code] = round(self.stock_by_crop.get(code, 0.0) + qty, 2)
            self.available_crop_codes.add(code)
        return last_tx

    def enqueue_dispatch(
        self, order_id: str, crop_code: str, market_name: str, quantity_kg: float
    ) -> DispatchOrder:
        """Enqueue a crop dispatch order into the FIFO queue after stock validation."""
        code = crop_code.strip().upper()
        available = self.stock_by_crop.get(code, 0.0)
        if not math.isfinite(quantity_kg) or quantity_kg <= 0:
            raise ValueError("Dispatch quantity must be positive.")
        if not re.fullmatch(r"DSP-\d{3,8}", order_id.strip().upper()):
            raise ValueError("Dispatch order ID must match DSP-XXX.")
        if not market_name.strip() or len(market_name.strip()) > 80:
            raise ValueError("Target market must contain 1 to 80 characters.")
        if quantity_kg > available:
            raise ValueError(
                f"Insufficient stock for {code}: available {available} kg, requested {quantity_kg} kg."
            )

        order = DispatchOrder(
            order_id=order_id.strip().upper(),
            crop_code=code,
            market_name=market_name.strip(),
            quantity_kg=round(quantity_kg, 2),
            created_at=datetime.now(UTC).isoformat(timespec="seconds"),
        )
        self.dispatch_queue.append(order)
        self.active_markets.add(order.market_name)
        return order

    def process_next_dispatch(self) -> DispatchOrder | None:
        """Dequeue the oldest dispatch order (FIFO), deduct stock, and push to undo stack."""
        if not self.dispatch_queue:
            return None

        order = self.dispatch_queue.popleft()
        available = self.stock_by_crop.get(order.crop_code, 0.0)
        if order.quantity_kg > available:
            raise ValueError(
                f"Cannot dispatch {order.order_id}: insufficient stock for {order.crop_code}."
            )

        remaining = round(available - order.quantity_kg, 2)
        self.stock_by_crop[order.crop_code] = remaining
        if remaining == 0.0:
            self.available_crop_codes.discard(order.crop_code)

        self.transaction_stack.append(
            {
                "action": "DISPATCH",
                "order_id": order.order_id,
                "crop_code": order.crop_code,
                "quantity_kg": order.quantity_kg,
                "note": f"Dispatched {order.order_id} to {order.market_name}",
                "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
            }
        )
        return order

    def get_best_market_for_crop(self, crop_code: str) -> dict | None:
        """Lookup highest-paying market price for a crop using the dict index."""
        prices = self.price_index.get(crop_code.strip().upper(), [])
        if not prices:
            return None
        return max(prices, key=lambda item: float(item["price_per_quintal"]))

    def snapshot(self) -> dict:
        """Return a serializable overview of all internal data structures."""
        return {
            "stock_by_crop": dict(sorted(self.stock_by_crop.items())),
            "active_markets": sorted(self.active_markets),
            "available_crop_codes": sorted(self.available_crop_codes),
            "recent_stack": list(reversed(self.transaction_stack[-8:])),
            "dispatch_queue": [order.to_dict() for order in self.dispatch_queue],
        }
