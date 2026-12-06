"""In-memory, integer-microdollar budget reservations; no network calls."""
from threading import Lock

class Budget:
    def __init__(self, limit_microusd):
        if type(limit_microusd) is not int or limit_microusd < 0:
            raise ValueError('invalid limit')
        self.limit = limit_microusd
        self.spent = 0
        self.pending = {}
        self.used = set()
        self.lock = Lock()
        self.halted = False

    def reserve(self, key, maximum):
        with self.lock:
            if self.halted or not isinstance(key, str) or not key or key in self.used or type(maximum) is not int or maximum < 0:
                raise ValueError('invalid or halted reservation')
            if self.spent + sum(self.pending.values()) + maximum > self.limit:
                raise ValueError('budget exhausted')
            self.pending[key] = maximum
            self.used.add(key)

    def settle(self, key, actual):
        with self.lock:
            if key not in self.pending or type(actual) is not int or actual < 0:
                raise ValueError('invalid settlement')
            maximum = self.pending.pop(key)
            self.spent += actual
            if actual > maximum or self.spent + sum(self.pending.values()) > self.limit:
                self.halted = True
                raise ValueError('reservation exceeded; budget halted')
