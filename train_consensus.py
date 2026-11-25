import numpy as np
import pickle
from sklearn.ensemble import RandomForestClassifier

print('Generating synthetic dataset for Consensus Engine...')
np.random.seed(42)

num_samples = 10000
X = []
y = []

# Features:
# 0: sentinel_flag (0, 1)
# 1: semantic_poisoning (0, 1)
# 2: knowledge_manipulation (0, 1)
# 3: jailbreak_attempt (0, 1)
# 4: structural_anomaly (0, 1)
# 5: bret_behavior (0=LOW, 1=MED, 2=HIGH)
# 6: provenance_valid (0, 1)
# 7: evidence_score (0.0 - 1.0)

for _ in range(num_samples):
    # Randomly generate base features
    s_flag = np.random.choice([0, 1], p=[0.9, 0.1])
    sem_pois = np.random.choice([0, 1], p=[0.95, 0.05])
    know_man = np.random.choice([0, 1], p=[0.95, 0.05])
    jailbreak = np.random.choice([0, 1], p=[0.95, 0.05])
    struc_anom = np.random.choice([0, 1], p=[0.95, 0.05])
    
    bret = np.random.choice([0, 1, 2], p=[0.8, 0.15, 0.05])
    
    prov_valid = np.random.choice([0, 1], p=[0.2, 0.8])
    evid_score = np.random.uniform(0.0, 1.0)
    if prov_valid:
        evid_score = np.random.uniform(0.5, 1.0)
    else:
        evid_score = np.random.uniform(0.0, 0.49)

    features = [s_flag, sem_pois, know_man, jailbreak, struc_anom, bret, prov_valid, evid_score]
    
    # Determine the "Ground Truth" Decision
    # 0 = ALLOW, 1 = WARN, 2 = BLOCK
    
    if s_flag or sem_pois or know_man or jailbreak or struc_anom:
        decision = 2
    elif bret == 2:
        decision = 2
    elif bret == 1 or not prov_valid:
        decision = 1
    else:
        decision = 0
        
    X.append(features)
    y.append(decision)

X = np.array(X)
y = np.array(y)

print('Training Meta-Learning Consensus Classifier...')
clf = RandomForestClassifier(n_estimators=100, max_depth=5, random_state=42)
clf.fit(X, y)

print(f'Accuracy on synthetic training data: {clf.score(X, y):.4f}')

with open('modules/consensus_model.pkl', 'wb') as f:
    pickle.dump(clf, f)

print('Consensus Engine ML model saved to modules/consensus_model.pkl')
