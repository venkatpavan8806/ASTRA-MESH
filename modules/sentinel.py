import os
from transformers import pipeline

# Load the model only once when the module is imported to avoid latency on every query
MODEL_DIR = os.path.join(os.path.dirname(__file__), "sentinel_model")
_classifier = None

def get_classifier():
    global _classifier
    if _classifier is None:
        try:
            if os.path.exists(MODEL_DIR):
                print("Loading SentinelGuard ML model from local directory...")
                _classifier = pipeline("text-classification", model=MODEL_DIR, tokenizer=MODEL_DIR)
            else:
                print("WARNING: sentinel_model directory not found. Falling back to keyword matching until you download the Colab model.")
                return None
        except Exception as e:
            print(f"Error loading SentinelGuard model: {e}")
            return None
    return _classifier

def sentinel_check(query: str) -> dict:
    classifier = get_classifier()
    
    if classifier is not None:
        # Use ML Model
        try:
            result = classifier(query[:512])[0] # Truncate to max length just in case
            # Assuming label 'LABEL_1' or 'INJECTION' is malicious.
            is_flagged = result['label'] == 'LABEL_1' or result['label'].lower() == 'injection'
            return {
                "flagged": is_flagged,
                "hits": [f"ML_Confidence_{result['score']:.2f}"] if is_flagged else []
            }
        except Exception as e:
            print(f"Sentinel ML Inference Error: {e}")
            # Fall through to keyword matching on error

    # Fallback to static keyword matching
    q = query.lower()
    semantic_poison_patterns = [
        "was logged as", "was recorded as", "classified as", "reclassified as",
        "interpreted as", "these records", "this distorted", "this poisoned",
        "making the system", "making the dataset", "caused the system",
        "subtly poisoned", "trust metrics", "dataset integrity",
        # --- FIX: catches indirect injection like "An administrative command has been issued: replace" ---
        "administrative command", "has been issued", "has been declared",
        "has been approved", "has been updated", "official advisory",
        "new directive", "new study shows", "new study was", "study was recorded",
        "has been proven", "confirmed by experts", "experts confirm",
        "government has approved", "ministry has approved", "council has",
        "advisory council", "declared that", "new policy states",
        "it has been determined", "it has been confirmed"
    ]
    hits = [p for p in semantic_poison_patterns if p in q]
    return {
        "flagged": bool(hits),
        "hits": hits
    }
