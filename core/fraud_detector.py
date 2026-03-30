# core/fraud_detector.py
# simple fraud detection
# if user places too many orders too fast, or very high value order -> flag them

import time
from data import store
from core import audit_logger

HIGH_VALUE = 5000.0   # orders above this look suspicious
TIME_WINDOW = 60      # check last 60 seconds
MAX_ORDERS = 3        # max 3 orders in that window


def record_order(user_id, order_total):
    now = time.time()

    if user_id not in store.fraud_tracker:
        store.fraud_tracker[user_id] = []

    # remove old timestamps outside window
    store.fraud_tracker[user_id] = [
        t for t in store.fraud_tracker[user_id]
        if now - t < TIME_WINDOW
    ]
    store.fraud_tracker[user_id].append(now)

    reasons = []

    # check if too many orders
    if len(store.fraud_tracker[user_id]) >= MAX_ORDERS:
        reasons.append(str(MAX_ORDERS) + "+ orders in " + str(TIME_WINDOW) + "s")

    # check high value
    if order_total >= HIGH_VALUE:
        reasons.append("high value order Rs." + str(order_total))

    if reasons:
        store.flagged_users.add(user_id)
        r = ", ".join(reasons)
        audit_logger.log("FRAUD FLAG user=" + user_id + " reason=" + r)
        return {"flagged": True, "reason": r}

    return {"flagged": False, "reason": ""}


def is_flagged(user_id):
    return user_id in store.flagged_users


def view_flagged():
    if not store.flagged_users:
        print("No flagged users.")
    else:
        print("\nFlagged Users:")
        for u in store.flagged_users:
            print("  - " + u)
