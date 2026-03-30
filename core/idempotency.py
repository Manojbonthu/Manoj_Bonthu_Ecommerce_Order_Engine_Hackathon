# core/idempotency.py
# prevents duplicate orders
# if user clicks place order twice with same cart, second one gets blocked

import hashlib
import json
from data import store


def make_key(user_id, cart_items):
    # create a unique hash from user + cart contents
    data = json.dumps(
        {"user": user_id, "items": sorted(cart_items.items())},
        sort_keys=True
    )
    return hashlib.sha256(data.encode()).hexdigest()[:16]


def check(key):
    # return existing order if key was already used
    return store.idempotency_keys.get(key)


def register(key, order_id):
    store.idempotency_keys[key] = order_id
