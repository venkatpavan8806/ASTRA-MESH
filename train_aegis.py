import json
import pickle
from sklearn.ensemble import IsolationForest
from sentence_transformers import SentenceTransformer

print('Loading embedding model...')
model = SentenceTransformer('all-MiniLM-L6-v2')

print('Generating baseline agricultural dataset...')
normal_queries = [
    "what is the best fertilizer for wheat?",
    "how to treat aphids on tomato plants",
    "when should I harvest rice?",
    "what are the signs of nitrogen deficiency in corn?",
    "best irrigation methods for sugarcane",
    "how to prevent powdery mildew",
    "optimal soil pH for potatoes",
    "how much water does cotton need?",
    "organic pesticide for cabbage",
    "when is the rabi season?"
] * 10 # Duplicate to create enough samples for Isolation Forest

print('Extracting embeddings...')
embeddings = model.encode(normal_queries)

print('Training AegisCore Isolation Forest...')
# Isolation forest learns what 'normal' embeddings look like
clf = IsolationForest(n_estimators=100, contamination=0.05, random_state=42)
clf.fit(embeddings)

with open('modules/aegis_model.pkl', 'wb') as f:
    pickle.dump(clf, f)

print('AegisCore ML model saved to modules/aegis_model.pkl')
