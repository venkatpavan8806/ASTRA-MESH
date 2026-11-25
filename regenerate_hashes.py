
import hashlib
import json
import os
import pandas as pd

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
CSV_FILE  = os.path.join(BASE_DIR, "master_agri_data.csv")
HASH_FILE = os.path.join(BASE_DIR, "dataset_hashes.json")


def hash_row(row: pd.Series) -> str:
    content = "|".join(str(v) for v in row.values).encode("utf-8")
    return hashlib.sha256(content).hexdigest()


print("Loading dataset...")
df = pd.read_csv(CSV_FILE, engine="python")
print(f"Total rows: {len(df)}")

hashes = {}
for i, (_, row) in enumerate(df.iterrows()):
    hashes[f"chunk_{i}"] = hash_row(row)
    if i % 5000 == 0:
        print(f"  Hashed {i}/{len(df)} rows...")

with open(HASH_FILE, "w") as f:
    json.dump(hashes, f, indent=2)

print(f" Hash file saved: {HASH_FILE}")
print(f" Total hashes: {len(hashes)}")