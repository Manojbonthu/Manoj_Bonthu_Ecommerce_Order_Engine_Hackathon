# services/order_service.py
# main order logic - place order, cancel, view etc
# this is the most important file in the project

import uuid
from data import store
from models.order import Order, OrderItem
from core import audit_logger, event_queue, idempotency, fraud_detector
from core.discount_engine import calculate_discount
from core.transaction import TransactionContext
from core.failure_injector import should_fail
from services import cart_service, payment_service
from services.product_service import get_product


def place_order(user_id):
    cart = store.carts.get(user_id)

    # cart empty check
    if not cart or cart.is_empty():
        return {"ok": False, "msg": "Cart is empty, add some items first"}

    # idempotency check - prevent duplicate orders
    idem_key = idempotency.make_key(user_id, {k: v.quantity for k, v in cart.items.items()})
    existing = idempotency.check(idem_key)
    if existing:
        return {"ok": False, "msg": "Looks like duplicate order. Existing order id: " + existing}

    # calculate final price with discounts
    disc = calculate_discount(cart)
    subtotal = disc["subtotal"]
    discount = disc["discount_amount"]
    final_total = disc["final_total"]

    # fraud check - warn if suspicious
    fraud = fraud_detector.record_order(user_id, final_total)
    if fraud["flagged"]:
        print("  WARNING: Suspicious activity for user " + user_id + ": " + fraud["reason"])
        audit_logger.log("FRAUD WARNING: " + user_id + " - " + fraud["reason"])

    order_id = "ORD-" + uuid.uuid4().hex[:8].upper()

    # use transaction context so if anything fails we rollback everything
    with TransactionContext(name=order_id) as tx:

        # step 1 - validate stock and deduct
        for pid, item in cart.items.items():
            p = get_product(pid)
            if not p:
                raise ValueError("Product not found: " + pid)

            if p.available_stock < item.quantity:
                raise ValueError("Not enough stock for " + pid + ". Available: " + str(p.available_stock))

            # simulate failure injection
            if should_fail("inventory_update"):
                raise RuntimeError("Injected failure in inventory update for " + pid)

            # deduct stock
            p.stock -= item.quantity
            p.reserved = max(0, p.reserved - item.quantity)

            # save undo function for this step
            _pid = pid
            _qty = item.quantity
            tx.add_step(
                "deduct stock " + _pid + " qty=" + str(_qty),
                lambda pp=_pid, qq=_qty: _restore_stock(pp, qq)
            )

        audit_logger.log("ORDER: stock deducted for " + order_id)

        # step 2 - create the order object
        if should_fail("order_creation"):
            raise RuntimeError("Injected failure during order creation")

        items_list = []
        for pid, item in cart.items.items():
            oi = OrderItem(
                product_id=pid,
                name=store.products[pid].name,
                quantity=item.quantity,
                unit_price=item.price_at_add,
            )
            items_list.append(oi)

        order = Order(
            order_id=order_id,
            user_id=user_id,
            items=items_list,
            total=subtotal,
            discount=discount,
            final_total=final_total,
            idempotency_key=idem_key,
        )
        store.orders[order_id] = order

        # undo for order creation = just delete it
        tx.add_step(
            "create order " + order_id,
            lambda oid=order_id: store.orders.pop(oid, None)
        )

        audit_logger.log("ORDER CREATED: " + order_id + " user=" + user_id + " total=Rs." + str(round(final_total, 2)))
        event_queue.emit("ORDER_CREATED", {"order_id": order_id, "user_id": user_id})

        # move to pending payment state
        order.transition("PENDING_PAYMENT")

        # step 3 - process payment
        pay = payment_service.process_payment(order_id, final_total, user_id)
        if not pay["ok"]:
            # payment failed - rollback will handle restoring stock
            raise RuntimeError("Payment failed: " + pay["msg"])

        # payment success
        order.transition("PAID")
        event_queue.emit("PAYMENT_SUCCESS", {"order_id": order_id, "amount": final_total})

        # clear the cart
        cart_service.clear_cart(user_id)

        # register idempotency key so duplicate orders get blocked
        idempotency.register(idem_key, order_id)
        tx.commit()

        audit_logger.log("ORDER COMPLETE: " + order_id + " Rs." + str(round(final_total, 2)))
        return {"ok": True, "msg": "Order placed successfully!", "order": order}


def _restore_stock(pid, qty):
    # undo function - puts stock back
    p = get_product(pid)
    if p:
        p.stock += qty
        audit_logger.log("ROLLBACK: restored " + str(qty) + " units to " + pid)


def cancel_order(order_id):
    order = store.orders.get(order_id)
    if not order:
        return {"ok": False, "msg": "Order not found: " + order_id}

    # cant cancel if already cancelled
    if order.state == "CANCELLED":
        return {"ok": False, "msg": "Order is already cancelled"}

    if order.state in ("DELIVERED", "SHIPPED"):
        return {"ok": False, "msg": "Cannot cancel order in state: " + order.state}

    if not order.transition("CANCELLED"):
        return {"ok": False, "msg": "Cannot cancel from state: " + order.state}

    # give stock back
    for item in order.items:
        p = get_product(item.product_id)
        if p:
            p.stock += item.quantity

    audit_logger.log("ORDER CANCELLED: " + order_id + " user=" + order.user_id)
    event_queue.emit("ORDER_CANCELLED", {"order_id": order_id})
    return {"ok": True, "msg": "Order " + order_id + " cancelled and stock restored"}


def advance_order_state(order_id, new_state):
    order = store.orders.get(order_id)
    if not order:
        return {"ok": False, "msg": "Order not found"}

    if order.transition(new_state):
        audit_logger.log("ORDER STATE: " + order_id + " -> " + new_state)
        return {"ok": True, "msg": "Order moved to " + new_state}

    return {"ok": False, "msg": "Invalid state change from " + order.state + " to " + new_state}


def view_all_orders(filter_state=None):
    orders = list(store.orders.values())

    if filter_state:
        orders = [o for o in orders if o.state == filter_state.upper()]

    if not orders:
        print("No orders found.")
        return

    label = "(" + filter_state + ")" if filter_state else ""
    print("\n========== ORDERS " + label + " ==========")
    for o in orders:
        print("\n" + str(o))
        print("-" * 40)


def search_order(order_id):
    order = store.orders.get(order_id)
    if not order:
        print("Order not found: " + order_id)
        return
    print("\n" + str(order))
