# services/cart_service.py
# handles cart operations - add, remove, update qty
# also manages stock reservations when items are added to cart

import time
import uuid
from models.cart import Cart, CartItem
from models.reservation import Reservation
from data import store
from core import audit_logger, lock_manager
from core.reservation_expiry import RESERVATION_TTL
from services import product_service


def _get_or_create_cart(user_id):
    if user_id not in store.carts:
        store.carts[user_id] = Cart(user_id=user_id)
    return store.carts[user_id]


def add_to_cart(user_id, pid, qty):
    if qty <= 0:
        return {"ok": False, "msg": "Quantity must be at least 1"}

    p = product_service.get_product(pid)
    if not p:
        return {"ok": False, "msg": "Product not found: " + pid}

    # grab the lock so no other user can touch this product at same time
    if not lock_manager.acquire(pid):
        return {"ok": False, "msg": "Could not lock product " + pid + ", try again"}

    try:
        cart = _get_or_create_cart(user_id)

        # check if enough stock available
        if p.available_stock < qty:
            return {
                "ok": False,
                "msg": "Not enough stock. Available: " + str(p.available_stock) + ", you want: " + str(qty)
            }

        # reserve this stock so nobody else can take it
        p.reserved += qty

        # create a reservation record with expiry time
        now = time.time()
        res_id = "RES-" + uuid.uuid4().hex[:8].upper()
        res = Reservation(
            reservation_id=res_id,
            user_id=user_id,
            product_id=pid,
            quantity=qty,
            created_at=now,
            expires_at=now + RESERVATION_TTL,
        )
        store.reservations[res_id] = res

        # update cart
        if pid in cart.items:
            cart.items[pid].quantity += qty
        else:
            cart.items[pid] = CartItem(
                product_id=pid,
                quantity=qty,
                price_at_add=p.price,
            )

        audit_logger.log("CART: user=" + user_id + " added " + pid + " qty=" + str(qty))
        return {"ok": True, "msg": "Added " + str(qty) + "x " + p.name + " to cart"}

    finally:
        # always release lock even if something went wrong
        lock_manager.release(pid)


def remove_from_cart(user_id, pid):
    cart = store.carts.get(user_id)
    if not cart or pid not in cart.items:
        return {"ok": False, "msg": "Item not in cart"}

    p = product_service.get_product(pid)
    qty = cart.items[pid].quantity

    # release the reserved stock
    if p:
        p.reserved = max(0, p.reserved - qty)

    # mark reservations as inactive
    for res in store.reservations.values():
        if res.user_id == user_id and res.product_id == pid and res.active:
            res.active = False

    del cart.items[pid]
    audit_logger.log("CART: user=" + user_id + " removed " + pid)
    return {"ok": True, "msg": "Removed " + pid + " from cart"}


def update_quantity(user_id, pid, new_qty):
    if new_qty <= 0:
        # if qty is 0 or less just remove it
        return remove_from_cart(user_id, pid)

    cart = store.carts.get(user_id)
    if not cart or pid not in cart.items:
        return {"ok": False, "msg": "Item not in cart"}

    p = product_service.get_product(pid)
    if not p:
        return {"ok": False, "msg": "Product not found"}

    old_qty = cart.items[pid].quantity
    diff = new_qty - old_qty  # positive means need more stock, negative means releasing

    if diff > 0 and p.available_stock < diff:
        return {"ok": False, "msg": "Not enough stock. Available: " + str(p.available_stock)}

    p.reserved += diff
    cart.items[pid].quantity = new_qty
    audit_logger.log("CART: user=" + user_id + " updated " + pid + " qty " + str(old_qty) + " -> " + str(new_qty))
    return {"ok": True, "msg": "Quantity updated to " + str(new_qty)}


def apply_coupon(user_id, code):
    from core.discount_engine import COUPONS
    cart = _get_or_create_cart(user_id)
    if code.upper() not in COUPONS:
        return {"ok": False, "msg": "Invalid coupon code: " + code}
    cart.coupon = code.upper()
    audit_logger.log("COUPON: user=" + user_id + " applied " + code.upper())
    return {"ok": True, "msg": "Coupon " + code.upper() + " applied"}


def view_cart(user_id):
    cart = store.carts.get(user_id)
    if not cart or cart.is_empty():
        print("Cart for " + user_id + " is empty")
        return
    from core.discount_engine import calculate_discount
    print("\n" + str(cart))
    res = calculate_discount(cart)
    if res["discount_amount"] > 0:
        print("  Discounts:")
        for b in res["breakdown"]:
            print("    " + b)
        print("  Final total after discount: Rs." + str(round(res["final_total"], 2)))


def clear_cart(user_id):
    # clear cart after order placed
    if user_id in store.carts:
        store.carts[user_id] = Cart(user_id=user_id)
