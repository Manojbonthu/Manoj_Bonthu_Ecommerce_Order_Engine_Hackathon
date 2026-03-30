# services/return_service.py
# handles product returns and refunds
# supports partial returns too (return only some items)

from data import store
from core import audit_logger, event_queue
from services.product_service import get_product


def return_items(order_id, return_req):
    # return_req is dict like {product_id: qty_to_return}

    order = store.orders.get(order_id)
    if not order:
        return {"ok": False, "msg": "Order not found: " + order_id}

    # only allow returns for paid/shipped/delivered orders
    if order.state not in ("PAID", "SHIPPED", "DELIVERED"):
        return {"ok": False, "msg": "Cannot return order in state: " + order.state}

    # build a map of what was ordered
    order_qty = {}
    for item in order.items:
        order_qty[item.product_id] = item.quantity

    already_returned = order.returned_items

    # validate return quantities
    errors = []
    for pid, qty in return_req.items():
        if pid not in order_qty:
            errors.append(pid + " was not in this order")
            continue
        already = already_returned.get(pid, 0)
        max_can_return = order_qty[pid] - already
        if qty <= 0:
            errors.append(pid + ": qty must be positive")
        elif qty > max_can_return:
            errors.append(pid + ": max you can return is " + str(max_can_return))

    if errors:
        return {"ok": False, "msg": "Return errors: " + "; ".join(errors)}

    # process the return
    total_refund = 0.0
    for pid, qty in return_req.items():
        # find unit price from the original order
        unit_price = 0.0
        for item in order.items:
            if item.product_id == pid:
                unit_price = item.unit_price
                break

        refund_for_this = qty * unit_price
        total_refund += refund_for_this

        # put stock back
        p = get_product(pid)
        if p:
            p.stock += qty

        # record what was returned
        order.returned_items[pid] = already_returned.get(pid, 0) + qty

        audit_logger.log(
            "RETURN: order=" + order_id +
            " product=" + pid +
            " qty=" + str(qty) +
            " refund=Rs." + str(round(refund_for_this, 2))
        )

    # update order total after refund
    order.final_total = max(0.0, order.final_total - total_refund)

    event_queue.emit("RETURN_PROCESSED", {"order_id": order_id, "refund": total_refund})
    audit_logger.log("RETURN DONE: order=" + order_id + " total_refund=Rs." + str(round(total_refund, 2)))

    return {
        "ok": True,
        "msg": "Return done. Refund amount: Rs." + str(round(total_refund, 2)),
        "refund": total_refund,
    }
