# core/audit_logger.py
# keeps track of everything that happens in the system
# we never delete logs, only append (immutable logs)

from datetime import datetime
from data import store


def log(msg):
    # add timestamp and save it
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = "[" + ts + "] " + msg
    store.audit_logs.append(entry)


def view_logs():
    if not store.audit_logs:
        print("No logs yet.")
        return
    print("\n========== AUDIT LOGS ==========")
    for entry in store.audit_logs:
        print(entry)
    print("=================================")
