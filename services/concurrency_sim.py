# services/concurrency_sim.py
# simulates multiple users trying to buy same product at same time
# good for testing if locks and stock reservation work correctly

import threading
from services import cart_service
from core import audit_logger


def simulate_concurrent_users(pid, users, qty_each):
    results = {}
    threads = []

    def try_add(user_id):
        # each user tries to add same product
        res = cart_service.add_to_cart(user_id, pid, qty_each)
        results[user_id] = res
        status = "SUCCESS" if res["ok"] else "FAILED - " + res["msg"]
        print("  [" + user_id + "] " + status)
        audit_logger.log(
            "CONCURRENT: " + user_id + " tried " + pid +
            " qty=" + str(qty_each) +
            " result=" + ("OK" if res["ok"] else "FAIL")
        )

    print("\nSimulating " + str(len(users)) + " users all trying to buy product " + pid + " (qty=" + str(qty_each) + " each)...")
    print("-" * 50)

    # create thread for each user
    for uid in users:
        t = threading.Thread(target=try_add, args=(uid,))
        threads.append(t)

    # start all threads at the same time
    for t in threads:
        t.start()

    # wait for all to finish
    for t in threads:
        t.join()

    wins = sum(1 for r in results.values() if r["ok"])
    print("-" * 50)
    print("Result: " + str(wins) + " out of " + str(len(users)) + " users succeeded")
    return results
