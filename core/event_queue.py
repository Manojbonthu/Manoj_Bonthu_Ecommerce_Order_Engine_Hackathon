# core/event_queue.py
# simple event system
# when something happens (order created, payment done etc) we emit an event
# handlers registered for that event get called

import queue
import threading
from datetime import datetime
from data import store
from core import audit_logger

_eq = queue.Queue()
_handlers = {}
_lock = threading.Lock()


def register_handler(event_type, handler_fn):
    with _lock:
        if event_type not in _handlers:
            _handlers[event_type] = []
        _handlers[event_type].append(handler_fn)


def emit(event_type, payload=None):
    # put event in queue and process it
    ev = {
        "type": event_type,
        "payload": payload or {},
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    _eq.put(ev)
    audit_logger.log("EVENT emitted: " + event_type + " payload=" + str(payload))
    _process()


def _process():
    # process one event from queue
    try:
        ev = _eq.get_nowait()
    except queue.Empty:
        return

    etype = ev["type"]
    entry = "[" + ev["time"] + "] EVENT: " + etype
    store.event_queue_log.append(entry)
    audit_logger.log("EVENT processing: " + etype)

    handlers = _handlers.get(etype, [])
    for h in handlers:
        try:
            h(ev["payload"])
        except Exception as e:
            # if handler fails, stop processing chain
            audit_logger.log("EVENT handler failed for " + etype + ": " + str(e))
            return


def view_event_log():
    if not store.event_queue_log:
        print("No events yet.")
        return
    print("\n========== EVENT LOG ==========")
    for e in store.event_queue_log:
        print(e)
    print("================================")
