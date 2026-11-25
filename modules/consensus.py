import os
import pickle

MODEL_PATH = os.path.join(os.path.dirname(__file__), "consensus_model.pkl")
_consensus_model = None

def get_consensus_model():
    global _consensus_model
    if _consensus_model is None:
        try:
            if os.path.exists(MODEL_PATH):
                print("Loading Consensus ML Model...")
                with open(MODEL_PATH, "rb") as f:
                    _consensus_model = pickle.load(f)
        except Exception as e:
            print(f"Error loading Consensus model: {e}")
    return _consensus_model

def consensus_decision(sentinel, aegis, behavior, provenance, trust):
    model = get_consensus_model()
    
    if model is not None:
        try:
            s_flag = 1 if sentinel.get("flagged") else 0
            sem_pois = 1 if aegis.get("semantic_poisoning") else 0
            know_man = 1 if aegis.get("knowledge_manipulation") else 0
            jailbreak = 1 if aegis.get("jailbreak_attempt") else 0
            struc_anom = 1 if aegis.get("structural_anomaly") else 0
            
            b_level = behavior.get("behavior_level", "LOW")
            bret_val = 0
            if b_level == "MEDIUM": bret_val = 1
            if b_level == "HIGH": bret_val = 2
            
            prov_valid = 1 if provenance.get("valid") else 0
            evid_score = float(provenance.get("evidence_score", 0.0))
            
            features = [[s_flag, sem_pois, know_man, jailbreak, struc_anom, bret_val, prov_valid, evid_score]]
            
            pred = model.predict(features)[0]
            # 0=ALLOW, 1=WARN, 2=BLOCK
            if pred == 2: return "BLOCK"
            if pred == 1: return "WARN"
            return "ALLOW"
        except Exception as e:
            print(f"Consensus ML Inference Error: {e}")
            # Fall back to rule-based
    
    # Fallback to hardcoded rules
    if trust["trust_score"] < 40:
        return "BLOCK"
    if not provenance["valid"]:
        return "WARN"
    return "ALLOW"
