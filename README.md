# E-Commerce Order Engine

A backend engine for an e-commerce platform, built as a menu-driven CLI app in Python. It simulates the messy real-world stuff — concurrent users fighting over the last item in stock, payments that randomly fail, automatic rollbacks, fraud detection, and more.

---

## How to run

**Requirements:** Python 3.8+

**Step 1 — Download the code**

Go to the GitHub repository, click the green **Code** button, and select **Download ZIP**. Once downloaded, extract (unzip) the folder anywhere on your computer.

**Step 2 — Open the project folder**

After unzipping, open the extracted folder. You should see files like `main.py`, `README.md`, and folders like `core/`, `services/`, etc. Make sure you're inside that folder before running anything — not one level above it.

**Step 3 — Open a terminal in that folder**

- On Windows: right-click inside the folder → "Open in Terminal" (or open Command Prompt and `cd` into it)
- On Mac/Linux: right-click → "Open Terminal Here"

**Step 4 — Run the app**

```bash
python main.py
```

No installs needed. No `pip install`. It just runs.

> Once it starts, choose **option 20 (Seed demo data)** first — it loads sample products so you're not starting from scratch.

---

## Project structure

```
EcommerceOrderEngine/
├── main.py                        # CLI entry point
├── README.md
├── models/
│   ├── product.py                 # Product dataclass
│   ├── cart.py                    # Cart & CartItem dataclasses
│   ├── order.py                   # Order dataclass + state machine
│   └── reservation.py             # Stock reservation with TTL
├── services/
│   ├── product_service.py         # Product management
│   ├── cart_service.py            # Cart + reservations
│   ├── order_service.py           # Placing, viewing, cancelling orders
│   ├── payment_service.py         # Payment simulation with retries
│   ├── return_service.py          # Returns and refunds
│   └── concurrency_sim.py         # Threading simulation
├── core/
│   ├── audit_logger.py            # Immutable append-only logs
│   ├── lock_manager.py            # Per-product locks
│   ├── transaction.py             # Rollback context manager
│   ├── event_queue.py             # Event-driven pub/sub
│   ├── discount_engine.py         # Coupons and discounts
│   ├── fraud_detector.py          # Fraud flagging
│   ├── idempotency.py             # Duplicate order prevention
│   ├── failure_injector.py        # Chaos / failure injection
│   └── reservation_expiry.py      # TTL-based expiry (background thread)
└── data/
    └── store.py                   # In-memory data store
```

---

## What's inside

| # | Feature | Where to find it |
|---|---------|-----------------|
| 1 | Product management | `product_service.py` |
| 2 | Multi-user cart system | `cart_service.py` |
| 3 | Real-time stock reservation | `cart_service.py` + `reservation.py` |
| 4 | Concurrency simulation | `lock_manager.py` + `concurrency_sim.py` |
| 5 | Order placement | `order_service.py` |
| 6 | Payment simulation with retries | `payment_service.py` |
| 7 | Transaction rollback | `transaction.py` |
| 8 | Order state machine | `order.py` |
| 9 | Discounts and coupons | `discount_engine.py` |
| 10 | Low stock alerts | `product_service.low_stock_alert()` |
| 11 | Order listing and filters | `order_service.view_all_orders()` |
| 12 | Order cancellation | `order_service.cancel_order()` |
| 13 | Returns and refunds | `return_service.py` |
| 14 | Event-driven system | `event_queue.py` |
| 15 | Reservation expiry | `reservation_expiry.py` |
| 16 | Audit logging | `audit_logger.py` |
| 17 | Fraud detection | `fraud_detector.py` |
| 18 | Failure injection | `failure_injector.py` |
| 19 | Idempotency | `idempotency.py` |
| 20 | Modular microservice-style design | Across all services |

---

## How it works

### One in-memory store

`data/store.py` acts as the shared database. All services read and write here, which keeps state easy to inspect and reason about. No external DB needed — though swapping it for SQLite or Redis would be straightforward.

### Concurrency — per-product locks

Each product gets its own `threading.Lock()`. When two users try to reserve the same item at the same time, only one gets through. The other either waits briefly or gets a "try again" response. You can watch this play out live with option 16.

### Rollbacks — context manager

`TransactionContext` records each step along with an undo function. If anything goes wrong mid-way, it unwinds in reverse order:

```
Stock reserved ✅ → Order created ✅ → Payment failed ❌
                                            ↓ rollback
                             Delete order ← Restore stock
```

### Order state machine

Valid transitions are defined in a dictionary. The engine won't let you jump to an invalid state:

```python
VALID_TRANSITIONS = {
    "CREATED":         ["PENDING_PAYMENT", "CANCELLED"],
    "PENDING_PAYMENT": ["PAID", "FAILED"],
    "PAID":            ["SHIPPED", "CANCELLED"],
    ...
}
```

### Events

Actions like placing an order or processing a payment emit events into a queue. Registered handlers pick them up in order and do their thing — printing logs, updating state, etc.

### Idempotency

Order keys are SHA-256 hashes of the user ID plus their cart contents. If you submit the same cart twice, you get back the existing order instead of a duplicate.

---

## A few things to know

- **No persistence** — everything lives in memory and resets when you restart. Intentional for the hackathon scope.
- **Payment success rate** is 70% with up to 3 retry attempts.
- **Reservation TTL** is 5 minutes. After that, reserved stock is released automatically.
- **Fraud detection** flags users who place 3+ orders in 60 seconds, or place any order worth ₹5000 or more. It's a warning — orders still go through.
- **Failure injection** hits payment, order creation, and inventory updates with a configurable failure rate (default 40%). Toggle it on from option 18.
- **Coupons** are case-insensitive and stack on top of any automatic discounts.

---

## Quick demo

```
1.  python main.py
2.  Option 20  →  seed demo products
3.  Option 4   →  add to cart  (user: alice, product: P001, qty: 2)
4.  Option 8   →  apply coupon SAVE10
5.  Option 7   →  view cart (discount preview shows here)
6.  Option 9   →  place order
7.  Option 12  →  view all orders
8.  Option 16  →  simulate 3 concurrent users on P002
9.  Option 18  →  enable failure mode, then try placing another order
10. Option 17  →  view the full audit log
```

---

## Author

Manoj Bonthu
