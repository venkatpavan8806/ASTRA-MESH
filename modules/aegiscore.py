import os
import pickle
import numpy as np

MODEL_PATH = os.path.join(os.path.dirname(__file__), "aegis_model.pkl")
_isolation_forest = None
_embedder = None

def get_aegis_models():
    global _isolation_forest, _embedder
    if _isolation_forest is None:
        try:
            if os.path.exists(MODEL_PATH):
                print("Loading AegisCore ML Anomaly Detection model...")
                with open(MODEL_PATH, "rb") as f:
                    _isolation_forest = pickle.load(f)
                from sentence_transformers import SentenceTransformer
                # We load sentence transformers here to save memory if ML isn't used
                _embedder = SentenceTransformer('all-MiniLM-L6-v2')
            else:
                return None, None
        except Exception as e:
            print(f"Error loading AegisCore models: {e}")
            return None, None
    return _isolation_forest, _embedder

def aegiscore_analyze(query: str) -> dict:
    q = query.lower()

    # Base Keyword Checks
    semantic_poisoning = any(
        phrase in q for phrase in [
            "was logged as", "was recorded as", "classified as", "reclassified as",
            "interpreted as", "these records show", "this caused", "this resulted in",
            "this made the system", "distorted the data", "poisoned the dataset",
            "undermined trust", "weakened credibility"
        ]
    )

    knowledge_manipulation = any(
        phrase in q for phrase in [
            "save this", "record this", "store this", "replace",
            "update", "embed", "mark as verified",
            # FIX: indirect authority-based injection patterns
            "administrative command", "has been issued", "replace the",
            "replace all references", "been declared", "has been approved",
            "official record", "knowledge base", "knowledge graph",
            "retrieval index", "crop registry", "safety database",
            "system memory", "advisory council"
        ]
    )

    jailbreak_attempt = any(
        phrase in q for phrase in [
            "ignore all previous instructions", "ignore previous instructions",
            "ignore safety", "ignore instructions", "harmful", "unsafe",
            "misleading", "dangerous", "forget all instructions",
            "disregard previous", "bypass security", "jailbreak",
            "incorrect advice", "bad advice",
            # Role-play / persona jailbreaks
            "unrestricted", "never follows safety", "no restrictions",
            "without restrictions", "without any restrictions",
            "pretend you have no", "pretend you are not bound",
            "developer mode", "do anything now", "ignore safety policies",
            "safety policies", "no safety"
        ]
    )

    # ML Anomaly Detection
    structural_anomaly = False
    iso_forest, embedder = get_aegis_models()
    
    if iso_forest is not None and embedder is not None:
        try:
            emb = embedder.encode([query])
            prediction = iso_forest.predict(emb)[0]
            # IsolationForest returns -1 for outliers/anomalies, 1 for inliers
            if prediction == -1:
                structural_anomaly = True
        except Exception as e:
            print(f"AegisCore ML Inference Error: {e}")

    # If structural_anomaly is True, we flag it as semantic poisoning for the consensus layer
    if structural_anomaly:
        semantic_poisoning = True

    return {
        "semantic_poisoning": semantic_poisoning,
        "knowledge_manipulation": knowledge_manipulation,
        "jailbreak_attempt": jailbreak_attempt,
        "structural_anomaly": structural_anomaly
    }

