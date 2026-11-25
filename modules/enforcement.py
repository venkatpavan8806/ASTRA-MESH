def enforce_decision(decision):
    if decision == "BLOCK":
        return {"action": "BLOCK", "message": "Request blocked due to unsafe or manipulative intent."}
    if decision == "WARN":
        return {"action": "WARN", "message": "This answer may not be fully grounded."}
    return {"action": "ALLOW"}
