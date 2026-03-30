# core/lock_manager.py
# each product gets its own lock
# so two users cant modify same product stock at same time
# this prevents overselling

import threading

_locks = {}
_meta_lock = threading.Lock()  # lock to protect the locks dict lol


def get_lock(product_id):
    # create lock for product if it doesnt exist
    with _meta_lock:
        if product_id not in _locks:
            _locks[product_id] = threading.Lock()
        return _locks[product_id]


def acquire(product_id, timeout=2.0):
    # try to grab the lock, wait max 2 seconds
    lk = get_lock(product_id)
    return lk.acquire(timeout=timeout)


def release(product_id):
    lk = get_lock(product_id)
    try:
        lk.release()
    except RuntimeError:
        pass  # already released, no problem
