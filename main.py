#!/usr/bin/env python3
# main.py
# entry point for the e-commerce order engine
# run this file to start the CLI menu

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core import audit_logger, event_queue
from core.reservation_expiry import start as start_expiry
from core.failure_injector import set_failure_mode, get_status
from services import product_service, cart_service, order_service, return_service
from services.concurrency_sim import simulate_concurrent_users
from data import store


# register event handlers
# these just print a message when an event fires

def on_order_created(payload):
    print("  [EVENT] Order " + payload.get("order_id", "") + " created for user " + payload.get("user_id", ""))

def on_payment_success(payload):
    amt = payload.get("amount", 0)
    print("  [EVENT] Payment confirmed for order " + payload.get("order_id", "") + " Rs." + str(round(amt, 2)))

def on_inventory_updated(payload):
    print("  [EVENT] Inventory updated: " + str(payload))

def on_return_processed(payload):
    print("  [EVENT] Return done for " + payload.get("order_id", "") + " refund=Rs." + str(payload.get("refund", 0)))

def on_order_cancelled(payload):
    print("  [EVENT] Order cancelled: " + payload.get("order_id", ""))

event_queue.register_handler("ORDER_CREATED", on_order_created)
event_queue.register_handler("PAYMENT_SUCCESS", on_payment_success)
event_queue.register_handler("INVENTORY_UPDATED", on_inventory_updated)
event_queue.register_handler("RETURN_PROCESSED", on_return_processed)
event_queue.register_handler("ORDER_CANCELLED", on_order_cancelled)


# helper functions

def get_input(prompt):
    return input(prompt).strip()

def get_int(prompt, default=None):
    val = input(prompt).strip()
    try:
        return int(val)
    except:
        return default

def get_float(prompt, default=None):
    val = input(prompt).strip()
    try:
        return float(val)
    except:
        return default

def show_result(res):
    if res["ok"]:
        print("  OK: " + res["msg"])
    else:
        print("  ERROR: " + res["msg"])


# menu action functions

def do_add_product():
    print("\n--- Add Product ---")
    pid   = get_input("  Product ID : ")
    name  = get_input("  Name       : ")
    price = get_float("  Price (Rs) : ", 0)
    stock = get_int("  Stock      : ", 0)
    if not pid or not name:
        print("  ERROR: ID and name required")
        return
    show_result(product_service.add_product(pid, name, price, stock))


def do_view_products():
    print("\n--- All Products ---")
    product_service.view_all_products()


def do_update_stock():
    print("\n--- Update Stock ---")
    pid   = get_input("  Product ID  : ")
    stock = get_int("  New stock   : ", -1)
    if stock < 0:
        print("  ERROR: invalid stock value")
        return
    show_result(product_service.update_stock(pid, stock))


def do_add_to_cart():
    print("\n--- Add to Cart ---")
    user = get_input("  User ID    : ")
    pid  = get_input("  Product ID : ")
    qty  = get_int("  Quantity   : ", 0)
    show_result(cart_service.add_to_cart(user, pid, qty))


def do_remove_from_cart():
    print("\n--- Remove from Cart ---")
    user = get_input("  User ID    : ")
    pid  = get_input("  Product ID : ")
    show_result(cart_service.remove_from_cart(user, pid))


def do_update_cart_qty():
    print("\n--- Update Cart Quantity ---")
    user = get_input("  User ID    : ")
    pid  = get_input("  Product ID : ")
    qty  = get_int("  New qty    : ", 0)
    show_result(cart_service.update_quantity(user, pid, qty))


def do_view_cart():
    print("\n--- View Cart ---")
    user = get_input("  User ID : ")
    cart_service.view_cart(user)


def do_apply_coupon():
    print("\n--- Apply Coupon ---")
    print("  Available: SAVE10 (10% off), FLAT200 (Rs.200 off)")
    user   = get_input("  User ID     : ")
    coupon = get_input("  Coupon code : ")
    show_result(cart_service.apply_coupon(user, coupon))


def do_place_order():
    print("\n--- Place Order ---")
    user = get_input("  User ID : ")
    print()
    res = order_service.place_order(user)
    if res["ok"]:
        print("\n  OK: " + res["msg"])
        print("\n" + str(res["order"]))
    else:
        print("  ERROR: " + res["msg"])


def do_cancel_order():
    print("\n--- Cancel Order ---")
    oid = get_input("  Order ID : ")
    show_result(order_service.cancel_order(oid))


def do_advance_state():
    print("\n--- Advance Order State ---")
    oid = get_input("  Order ID : ")
    print("  Options: PENDING_PAYMENT, PAID, SHIPPED, DELIVERED, FAILED, CANCELLED")
    state = get_input("  New state : ").upper()
    show_result(order_service.advance_order_state(oid, state))


def do_view_orders():
    print("\n--- View Orders ---")
    print("  Filter options: ALL, PAID, CANCELLED, FAILED, DELIVERED, SHIPPED, PENDING_PAYMENT")
    f = get_input("  Filter (enter for ALL): ").upper() or None
    order_service.view_all_orders(f)


def do_search_order():
    print("\n--- Search Order ---")
    oid = get_input("  Order ID : ")
    order_service.search_order(oid)


def do_low_stock():
    print("\n--- Low Stock Alert ---")
    t = get_int("  Threshold (default=3): ", 3)
    product_service.low_stock_alert(t)


def do_return_product():
    print("\n--- Return Product ---")
    oid = get_input("  Order ID : ")
    returns = {}
    print("  Enter items to return (leave product ID blank to stop):")
    while True:
        pid = get_input("    Product ID : ")
        if not pid:
            break
        qty = get_int("    Quantity   : ", 0)
        if qty > 0:
            returns[pid] = qty
    if not returns:
        print("  No items entered.")
        return
    show_result(return_service.return_items(oid, returns))


def do_concurrent_sim():
    print("\n--- Concurrent User Simulation ---")
    product_service.view_all_products()
    pid   = get_input("  Product ID          : ")
    count = get_int("  Number of users (2-10): ", 3)
    qty   = get_int("  Qty each user wants  : ", 1)
    count = max(2, min(count, 10))
    users = ["USER_" + str(i+1) for i in range(count)]
    simulate_concurrent_users(pid, users, qty)


def do_view_logs():
    print("\n--- Audit Logs ---")
    audit_logger.view_logs()


def do_failure_mode():
    print("\n--- Failure Injection ---")
    print("  " + get_status())
    print("  1. Turn ON")
    print("  2. Turn OFF")
    ch = get_input("  Choice: ")
    if ch == "1":
        rate = get_float("  Failure rate (0.0 to 1.0, default 0.4): ", 0.4)
        set_failure_mode(True, rate)
    elif ch == "2":
        set_failure_mode(False)
    else:
        print("  Invalid choice")


def do_fraud_report():
    print("\n--- Fraud Report ---")
    from core.fraud_detector import view_flagged
    view_flagged()


def do_seed_data():
    # loads some demo products for quick testing
    print("\n--- Loading Demo Data ---")
    demos = [
        ("P001", "Wireless Headphones",  2999.0, 10),
        ("P002", "Mechanical Keyboard",  4499.0,  5),
        ("P003", "USB-C Hub",             899.0, 20),
        ("P004", "Laptop Stand",         1299.0,  2),
        ("P005", "Webcam HD",            1799.0,  0),
    ]
    for pid, name, price, stock in demos:
        r = product_service.add_product(pid, name, price, stock)
        mark = "OK" if r["ok"] else "SKIP"
        print("  [" + mark + "] " + pid + " - " + name)
    print("  Done! Try using USER_DEMO as user id.")


# main menu

MENU = """
  E-Commerce Order Engine
  ───────────────────────

  Products
    1  Add product          2  View all products
    3  Update stock        10  Low stock alert

  Cart
    4  Add to cart          5  Remove from cart
    6  Update quantity      7  View cart
    8  Apply coupon

  Orders
    9  Place order         11  Cancel order
   12  View orders         13  Search order
   14  Advance order state 15  Return product

  Tools
   16  Concurrent sim      17  View audit logs
   18  Failure mode        19  Fraud report
   20  Seed demo data       0  Exit
"""

ACTIONS = {
    "1":  do_add_product,
    "2":  do_view_products,
    "3":  do_update_stock,
    "4":  do_add_to_cart,
    "5":  do_remove_from_cart,
    "6":  do_update_cart_qty,
    "7":  do_view_cart,
    "8":  do_apply_coupon,
    "9":  do_place_order,
    "10": do_low_stock,
    "11": do_cancel_order,
    "12": do_view_orders,
    "13": do_search_order,
    "14": do_advance_state,
    "15": do_return_product,
    "16": do_concurrent_sim,
    "17": do_view_logs,
    "18": do_failure_mode,
    "19": do_fraud_report,
    "20": do_seed_data,
}


def main():
    print("\nStarting E-Commerce Order Engine...")
    start_expiry()  # start background thread for reservation expiry
    audit_logger.log("SYSTEM STARTED")

    while True:
        print(MENU)
        choice = get_input("  Enter choice: ")

        if choice == "0":
            print("\nGoodbye!\n")
            audit_logger.log("SYSTEM SHUTDOWN")
            sys.exit(0)

        action = ACTIONS.get(choice)
        if action:
            try:
                action()
            except KeyboardInterrupt:
                print("\n  Cancelled.")
            except Exception as e:
                print("  ERROR: " + str(e))
                audit_logger.log("UNHANDLED ERROR: " + str(e))
        else:
            print("  Invalid choice, try again")


if __name__ == "__main__":
    main()
