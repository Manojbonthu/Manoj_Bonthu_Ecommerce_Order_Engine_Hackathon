# store.py
# basically this is like our database but in memory
# all services use this to read/write data

products = {}       # product_id -> Product object
carts = {}          # user_id -> Cart
orders = {}         # order_id -> Order
reservations = {}   # reservation_id -> Reservation
audit_logs = []     # logs list, we only append never delete
event_queue_log = []  # just keeping track of events that fired
idempotency_keys = {}  # to avoid duplicate orders
fraud_tracker = {}    # user_id -> list of timestamps
flagged_users = set()  # users we think are doing something suspicious
