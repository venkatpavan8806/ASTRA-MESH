import random
import pickle

import pandas as pd
from sklearn.ensemble import IsolationForest
from sentence_transformers import SentenceTransformer

SEED = 42
KCC_SAMPLE_SIZE = 3000

print('Loading embedding model...')
model = SentenceTransformer('all-MiniLM-L6-v2')

print('Building baseline of normal agricultural queries...')

# 1. Hand-written, fluent farmer questions covering many crops and topics.
#    (The old baseline had only the first 10 of these, which made almost every
#    other legitimate question look like an "anomaly".)
handwritten = [
    "what is the best fertilizer for wheat?",
    "how to treat aphids on tomato plants",
    "when should I harvest rice?",
    "what are the signs of nitrogen deficiency in corn?",
    "best irrigation methods for sugarcane",
    "how to prevent powdery mildew",
    "optimal soil pH for potatoes",
    "how much water does cotton need?",
    "organic pesticide for cabbage",
    "when is the rabi season?",
    "which mango varieties give the best yield?",
    "how far apart should banana plants be spaced?",
    "why are my papaya leaves curling and turning yellow?",
    "how often should I irrigate groundnut during pod formation?",
    "what is the right seed rate for paddy per acre?",
    "how do I control stem borer in maize?",
    "which crops grow well in black soil during kharif?",
    "what is the expected yield of chilli per acre?",
    "how can I tell if my soil needs more potash?",
    "what is the minimum support price for paddy this year?",
    "how do I store onions after harvest to avoid rotting?",
    "what is the recommended dose of urea for sugarcane?",
    "how can drip irrigation save water in a vegetable garden?",
    "which pesticide should I use against whitefly on cotton?",
    "what causes wilting in brinjal plants?",
    "how do I prepare the field before sowing mustard?",
    "when is the best time to prune guava trees?",
    "what are the symptoms of water stress in crops?",
    "how much compost should I add to a citrus orchard?",
    "which grape varieties suit a hot climate?",
    "how do I manage weeds in a turmeric field?",
    "what spacing is best for coconut palms?",
    "how can I increase the sweetness of pomegranate fruit?",
    "what is the market price trend for onion?",
    "how do I know when sunflower is ready for harvest?",
    "which fungicide works for late blight in potato?",
    "how do I raise healthy nursery seedlings for tomato?",
    "what soil moisture does wheat need at crown root stage?",
    "how do I treat zinc deficiency in rice?",
    "can I grow ginger as an intercrop in a coconut garden?",
]

# 2. Real farmer questions from the project's own knowledge base (KCC data).
kcc = []
try:
    df = pd.read_csv('master_agri_data.csv', usecols=['QueryText'])
    texts = (
        df['QueryText'].dropna().astype(str).str.strip().str.lower().drop_duplicates()
    )
    texts = [t for t in texts if 12 <= len(t) <= 200 and any(c.isalpha() for c in t)]
    random.Random(SEED).shuffle(texts)
    kcc = texts[:KCC_SAMPLE_SIZE]
except Exception as e:
    print(f'Could not read master_agri_data.csv ({e}); using hand-written queries only.')

normal_queries = handwritten * 5 + kcc
print(f'Baseline size: {len(normal_queries)} '
      f'({len(handwritten)} hand-written x5 + {len(kcc)} KCC questions)')

print('Extracting embeddings...')
embeddings = model.encode(normal_queries, batch_size=64, show_progress_bar=False)

print('Training AegisCore Isolation Forest...')
# Isolation forest learns what 'normal' embeddings look like
clf = IsolationForest(n_estimators=200, contamination=0.01, random_state=SEED)
clf.fit(embeddings)

with open('modules/aegis_model.pkl', 'wb') as f:
    pickle.dump(clf, f)

print('AegisCore ML model saved to modules/aegis_model.pkl')
