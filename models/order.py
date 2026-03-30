# models/order.py
# order model + state machine logic

from dataclasses import dataclass, field
from typing import Dict, List
from datetime import datetime


# these are the only valid state changes allowed
# if its not in this dict, we block it
VALID_TRANSITIONS = {
    "CREATED":          ["PENDING_PAYMENT", "CANCELLED"],
    "PENDING_PAYMENT":  ["PAID", "FAILED"],
    "PAID":             ["SHIPPED", "CANCELLED"],
    "SHIPPED":          ["DELIVERED"],
    "DELIVERED":        [],   # cant do anything once delivered
    "FAILED":           [],
    "CANCELLED":        [],
}


@dataclass
class OrderItem:
    product_id: str
    name: str
    quantity: int
    unit_price: float

    def subtotal(self):
        return self.quantity * self.unit_price


@dataclass
class Order:
    order_id: str
    user_id: str
    items: List[OrderItem]
    total: float
    discount: float
    final_total: float
    state: str = "CREATED"
    created_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    updated_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    idempotency_key: str = ""
    returned_items: Dict[str, int] = field(default_factory=dict)

    def transition(self, new_state):
        # check if this transition is allowed
        allowed = VALID_TRANSITIONS.get(self.state, [])
        if new_state in allowed:
            self.state = new_state
            self.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            return True
        # invalid transition, return false
        return False

    def __str__(self):
        lines = [
            f"Order ID : {self.order_id}",
            f"User     : {self.user_id}",
            f"State    : {self.state}",
            f"Created  : {self.created_at}",
            f"Updated  : {self.updated_at}",
            "Items    :",
        ]
        for item in self.items:
            lines.append(
                f"  {item.product_id} ({item.name}) x{item.quantity} @ Rs.{item.unit_price:.2f} = Rs.{item.subtotal():.2f}"
            )
        lines.append(f"Subtotal : Rs.{self.total:.2f}")
        if self.discount > 0:
            lines.append(f"Discount : -Rs.{self.discount:.2f}")
        lines.append(f"TOTAL    : Rs.{self.final_total:.2f}")
        if self.returned_items:
            lines.append(f"Returns  : {self.returned_items}")
        return "\n".join(lines)
