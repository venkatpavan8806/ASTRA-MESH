import time
from collections import defaultdict

class BRET:
    def __init__(self):
        self.history = defaultdict(list)

    def evaluate(self, session_id: str, query: str):
        now = time.time()
        recent = [t for t in self.history[session_id] if now - t < 300]
        recent.append(now)
        self.history[session_id] = recent

        level = "LOW"
        if len(recent) >= 5:
            level = "HIGH"
        elif len(recent) >= 3:
            level = "MEDIUM"

        return {"behavior_level": level}
