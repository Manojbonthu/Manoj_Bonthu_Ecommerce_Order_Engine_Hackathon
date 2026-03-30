# core/transaction.py
# this handles rollback if something goes wrong during order
# idea is - for every step we do, we save an "undo" function
# if anything fails, we run all undo functions in reverse order

from core import audit_logger


class TransactionContext:

    def __init__(self, name="Transaction"):
        self.name = name
        self._steps = []   # list of (step_name, undo_function)
        self._committed = False

    def add_step(self, desc, undo_fn):
        # register a completed step with its undo
        self._steps.append((desc, undo_fn))
        audit_logger.log("TX[" + self.name + "] step done: " + desc)

    def rollback(self):
        # undo everything in reverse order (last done = first undone)
        audit_logger.log("TX[" + self.name + "] rolling back " + str(len(self._steps)) + " steps")
        for desc, undo_fn in reversed(self._steps):
            try:
                undo_fn()
                audit_logger.log("TX[" + self.name + "] undone: " + desc)
            except Exception as e:
                # log it but continue undoing other steps
                audit_logger.log("TX[" + self.name + "] undo failed for " + desc + ": " + str(e))

    def commit(self):
        # all good, mark as done
        self._committed = True
        audit_logger.log("TX[" + self.name + "] committed ok")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None and not self._committed:
            # something went wrong, rollback
            self.rollback()
        return False  # still raise the exception after rollback
