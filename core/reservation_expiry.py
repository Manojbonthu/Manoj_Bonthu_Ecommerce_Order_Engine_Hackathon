# core/reservation_expiry.py
# background thread that checks for expired reservations
# if user added to cart but didnt place order in time, we release that stock

import time
import threading
from data import store
from core import audit_logger

RESERVATION_TTL = 300   # 5 minutes, after this we free the stock
_running = False
_thread = None


def _worker():
    while _running:
        time.sleep(10)  # check every 10 seconds
        _release_expired()


def _release_expired():
    now = time.time()
    for res in store.reservations.values():
        if res.active and now > res.expires_at:
            # reservation expired, release the stock back
            p = store.products.get(res.product_id)
            if p:
                p.reserved = max(0, p.reserved - res.quantity)
            res.active = False
            audit_logger.log(
                "RESERVATION EXPIRED: " + res.reservation_id +
                " user=" + res.user_id +
                " product=" + res.product_id +
                " qty=" + str(res.quantity)
            )


def start():
    global _running, _thread
    if not _running:
        _running = True
        _thread = threading.Thread(target=_worker, daemon=True)
        _thread.start()


def stop():
    global _running
    _running = False
