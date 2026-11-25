import json
from datetime import datetime

def log_event(query, sentinel, aegis, trust, decision):
    record = {
        "timestamp": datetime.utcnow().isoformat(),
        "query": query,
        "sentinel": sentinel,
        "aegis": aegis,
        "trust": trust,
        "decision": decision
    }
    with open("audit_logs.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
