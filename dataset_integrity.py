"""
Dataset Integrity Checker — uses pipe-separated row hashing.
Must match regenerate_hashes.py method exactly.
"""

import hashlib
import json
import os
import pandas as pd

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
HASH_FILE = os.path.join(BASE_DIR, "dataset_hashes.json")
CSV_FILE  = os.path.join(BASE_DIR, "master_agri_data.csv")


def hash_row(row: pd.Series) -> str:
    content = "|".join(str(v) for v in row.values).encode("utf-8")
    return hashlib.sha256(content).hexdigest()


def verify_dataset_integrity() -> dict:
    if not os.path.exists(HASH_FILE):
        return {
            "status": "SKIP",
            "message": "  Hash file not found. Run regenerate_hashes.py first.",
            "tampered_chunks": []
        }

    if not os.path.exists(CSV_FILE):
        return {
            "status": "ERROR",
            "message": " Dataset CSV not found.",
            "tampered_chunks": []
        }

    try:
        with open(HASH_FILE, "r") as f:
            stored_hashes = json.load(f)

        df = pd.read_csv(CSV_FILE, engine="python")

        tampered = []
        total    = 0

        for i, (_, row) in enumerate(df.iterrows()):
            chunk_key = f"chunk_{i}"
            row_hash  = hash_row(row)
            total    += 1

            if chunk_key in stored_hashes:
                if row_hash != stored_hashes[chunk_key]:
                    tampered.append(chunk_key)

        if tampered:
            return {
                "status": "TAMPERED",
                "message": f" Dataset integrity FAILED — {len(tampered)} row(s) modified!",
                "tampered_chunks": tampered
            }

        return {
            "status": "OK",
            "message": f" Dataset integrity verified. All {total} rows are clean.",
            "tampered_chunks": []
        }

    except Exception as e:
        return {
            "status": "ERROR",
            "message": f" Integrity check error: {str(e)}",
            "tampered_chunks": []
        }


if __name__ == "__main__":
    result = verify_dataset_integrity()
    print(result["message"])