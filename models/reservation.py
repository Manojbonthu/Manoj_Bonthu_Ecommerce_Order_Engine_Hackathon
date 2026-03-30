# models/reservation.py
# when user adds to cart, we create a reservation to hold that stock
# reservation expires after some time if order not placed

from dataclasses import dataclass
from datetime import datetime
import time


@dataclass
class Reservation:
    reservation_id: str
    user_id: str
    product_id: str
    quantity: int
    created_at: float   # unix timestamp
    expires_at: float   # unix timestamp, after this we release the stock
    active: bool = True

    def is_expired(self):
        # check if time has passed expiry
        return time.time() > self.expires_at and self.active
