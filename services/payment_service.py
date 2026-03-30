# services/payment_service.py
# simulates payment processing with retries
# sometimes payment fails randomly, we retry 3 times

import random
import time
from core import audit_logger
from core.failure_injector import should_fail

MAX_TRIES = 3
WAIT_BETWEEN = 0.5   # wait half second before retry


def process_payment(order_id, amount, user_id):
    audit_logger.log("PAYMENT START: order=" + order_id + " amount=Rs." + str(round(amount, 2)))

    for attempt in range(1, MAX_TRIES + 1):
        print("  Payment attempt " + str(attempt) + "/" + str(MAX_TRIES) + "...", end=" ")
        audit_logger.log("PAYMENT attempt " + str(attempt) + " for " + order_id)

        # check if failure injector wants to fail this
        if should_fail("payment"):
            print("FAILED (injected)")
            if attempt < MAX_TRIES:
                time.sleep(WAIT_BETWEEN)
            continue

        # random success - 70% chance
        if random.random() < 0.70:
            print("SUCCESS")
            audit_logger.log("PAYMENT SUCCESS: order=" + order_id + " attempt=" + str(attempt))
            return {"ok": True, "msg": "Payment done", "attempts": attempt}
        else:
            print("FAILED")
            audit_logger.log("PAYMENT FAILED: order=" + order_id + " attempt=" + str(attempt))
            if attempt < MAX_TRIES:
                print("  Retrying...")
                time.sleep(WAIT_BETWEEN)

    # all attempts failed
    audit_logger.log("PAYMENT EXHAUSTED: order=" + order_id)
    return {"ok": False, "msg": "Payment failed after " + str(MAX_TRIES) + " attempts", "attempts": MAX_TRIES}
