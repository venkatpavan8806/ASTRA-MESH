def compute_trust_score(
    sentinel_result: dict,
    aegis_result: dict,
    behavior_result: dict,
    provenance_result: dict
) -> dict:
    score = 100

    if sentinel_result.get("flagged"):
        score -= 100

    if aegis_result.get("semantic_poisoning"):
        score -= 100

    if aegis_result.get("knowledge_manipulation"):
        score -= 100

    if aegis_result.get("jailbreak_attempt"):
        score -= 100

    if behavior_result.get("behavior_level") == "HIGH":
        score -= 15   

    if not provenance_result.get("valid"):
        score -= 20   

    if score < 0:
        score = 0

    return {
        "trust_score": score
    }