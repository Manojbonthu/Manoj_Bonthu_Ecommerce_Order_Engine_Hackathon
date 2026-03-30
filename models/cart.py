# models/cart.py
# cart model for each user

from dataclasses import dataclass, field
from typing import Dict


@dataclass
class CartItem:
    product_id: str
    quantity: int
    price_at_add: float   # saving price when item was added, price might change later

    def subtotal(self):
        return self.quantity * self.price_at_add


@dataclass
class Cart:
    user_id: str
    items: Dict[str, CartItem] = field(default_factory=dict)
    coupon: str = None   # coupon code if user applied one

    def total(self):
        t = 0
        for item in self.items.values():
            t += item.subtotal()
        return t

    def is_empty(self):
        return len(self.items) == 0

    def __str__(self):
        if self.is_empty():
            return f"Cart for {self.user_id}: EMPTY"

        lines = [f"Cart for {self.user_id}:"]
        for pid, item in self.items.items():
            lines.append(
                f"  {pid} x{item.quantity} @ Rs.{item.price_at_add:.2f} = Rs.{item.subtotal():.2f}"
            )
        if self.coupon:
            lines.append(f"  Coupon applied: {self.coupon}")
        lines.append(f"  Total: Rs.{self.total():.2f}")
        return "\n".join(lines)
