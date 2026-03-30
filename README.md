# 🛒 Distributed E-Commerce Order Engine

A robust, scalable backend engine for an e-commerce platform, built as a menu-driven CLI application in Python. Simulates real-world e-commerce behaviors including concurrency, payment failures, rollbacks, fraud detection, and more.

---

## 🚀 How to Run

**Requirements:** Python 3.8+

```bash
# Clone the repo
git clone https://github.com/<YourName>/EcommerceOrderEngine_Hackathon.git
cd EcommerceOrderEngine_Hackathon

# Run directly — no external dependencies needed
python main.py
```

> Tip: Choose option **20 (Seed Demo Data)** first to load sample products instantly.

---

## 📁 Project Structure

```
EcommerceOrderEngine/
├── main.py                        # CLI menu entry point
├── README.md
├── models/
│   ├── product.py                 # Product dataclass
│   ├── cart.py                    # Cart & CartItem dataclasses
│   ├── order.py                   # Order dataclass + state machine
│   └── reservation.py             # Stock reservation with TTL
├── services/
│   ├── product_service.py         # Task 1, 10 — product management
│   ├── cart_service.py            # Task 2, 3 — cart + reservation
│   ├── order_service.py           # Task 5, 7, 8, 11, 12, 14, 17, 19
│   ├── payment_service.py         # Task 6 — payment simulation
│   ├── return_service.py          # Task 13 — returns & refunds
│   └── concurrency_sim.py         # Task 4 — threading simulation
├── core/
│   ├── audit_logger.py            # Task 16 — immutable logs
│   ├── lock_manager.py            # Task 4 — per-product locks
│   ├── transaction.py             # Task 7 — rollback context manager
│   ├── event_queue.py             # Task 14 — event-driven system
│   ├── discount_engine.py         # Task 9 — coupons & discounts
│   ├── fraud_detector.py          # Task 17 — fraud detection
│   ├── idempotency.py             # Task 19 — duplicate order prevention
│   ├── failure_injector.py        # Task 18 — chaos/failure injection
│   └── reservation_expiry.py      # Task 15 — TTL-based expiry
└── data/
    └── store.py                   # In-memory data store (single source of truth)
```

---

## ✅ Features Implemented

| Task | Feature | Implementation |
|------|---------|----------------|
| 1 | Product Management | `product_service.py` |
| 2 | Multi-User Cart System | `cart_service.py` |
| 3 | Real-Time Stock Reservation | `cart_service.py` + `reservation.py` |
| 4 | Concurrency Simulation | `lock_manager.py` + `concurrency_sim.py` |
| 5 | Order Placement Engine | `order_service.py` |
| 6 | Payment Simulation (retry) | `payment_service.py` |
| 7 | Transaction Rollback | `transaction.py` (context manager) |
| 8 | Order State Machine | `order.py` (VALID_TRANSITIONS dict) |
| 9 | Discount & Coupon Engine | `discount_engine.py` |
| 10 | Inventory Alert System | `product_service.low_stock_alert()` |
| 11 | Order Management | `order_service.view_all_orders()` |
| 12 | Order Cancellation | `order_service.cancel_order()` |
| 13 | Return & Refund System | `return_service.py` |
| 14 | Event-Driven System | `event_queue.py` |
| 15 | Reservation Expiry | `reservation_expiry.py` (background thread) |
| 16 | Audit Logging | `audit_logger.py` (immutable append) |
| 17 | Fraud Detection | `fraud_detector.py` |
| 18 | Failure Injection | `failure_injector.py` |
| 19 | Idempotency Handling | `idempotency.py` |
| 20 | Microservice Simulation | Modular services with loose coupling |

---

## 🧠 Design Approach

### Architecture
- **Microservice-style modules**: Each concern (Product, Cart, Order, Payment) is its own service with no direct cross-imports — only through well-defined function calls.
- **Single in-memory store** (`data/store.py`): Acts as a shared database. All services read/write here, making state easy to inspect.

### Key Design Patterns

#### 1. Concurrency — Per-Product Locks
Each product gets its own `threading.Lock()`. When two users try to reserve the same product simultaneously, only one acquires the lock. The other either waits briefly or gets a "try again" response.

#### 2. Atomic Transactions — Context Manager Rollback
`TransactionContext` records each completed step with an undo lambda. If any step raises an exception, `__exit__` calls `rollback()` in LIFO order:
```
Stock Reserved ✅ → Order Created ✅ → Payment Failed ❌
                                         ↓ rollback
                          Delete order ← Restore stock
```

#### 3. Order State Machine
A dictionary of valid transitions enforces lifecycle rules:
```python
VALID_TRANSITIONS = {
    "CREATED":         ["PENDING_PAYMENT", "CANCELLED"],
    "PENDING_PAYMENT": ["PAID", "FAILED"],
    "PAID":            ["SHIPPED", "CANCELLED"],
    ...
}
```
Any invalid transition returns `False` and is blocked.

#### 4. Event-Driven System
Events like `ORDER_CREATED`, `PAYMENT_SUCCESS` are emitted into a queue. Registered handlers process them in FIFO order. A handler failure stops the chain.

#### 5. Idempotency
Order placement keys are SHA-256 hashes of `(user_id + sorted cart items)`. Submitting the same cart twice returns the existing order ID instead of creating a duplicate.

---

## 📌 Assumptions

1. **No persistent storage** — all data is in-memory and resets on restart. (Easily replaceable with SQLite or Redis.)
2. **Payment is simulated** — 70% random success rate with up to 3 retry attempts.
3. **Reservation TTL** is 5 minutes (configurable in `reservation_expiry.py`).
4. **Fraud detection** flags users placing 3+ orders within 60 seconds, or placing high-value orders (≥ ₹5000). Flagging is a warning — it does not block the order.
5. **Failure injection** applies a configurable probability (default 40%) to payment, order creation, and inventory update steps.
6. **Coupons are case-insensitive** and applied after automatic discounts.

---

## 🎮 Quick Demo Walkthrough

```
1. Run: python main.py
2. Choose 20 → Seed demo products
3. Choose 4  → Add to cart (User: alice, Product: P001, Qty: 2)
4. Choose 8  → Apply coupon SAVE10
5. Choose 7  → View cart (see discount preview)
6. Choose 9  → Place order
7. Choose 12 → View all orders
8. Choose 16 → Simulate 3 concurrent users on P002
9. Choose 18 → Enable failure mode, then try placing another order
10. Choose 17 → View full audit log
```

---

## 👤 Author

Built for the Distributed E-Commerce Order Engine Hackathon Challenge.
