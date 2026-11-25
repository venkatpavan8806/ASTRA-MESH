import pandas as pd
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document
import os

# CONFIG
CSV_FILE = "master_agri_data.csv"
SAVE_PATH = "."
BATCH_SIZE = 2000


# LOAD DATASET
print("Loading dataset...")

df = pd.read_csv(CSV_FILE, engine="python")

# remove empty rows
df = df.dropna(subset=["QueryText", "KCCAns"])

print(f"Total valid rows: {len(df)}")


# CLEAN TEXT
def clean_text(text):
    if not isinstance(text, str):
        return ""

    text = text.replace("\n", " ")
    text = text.replace("\r", " ")
    return text.strip()


# CREATE DOCUMENTS
documents = []

for i, row in df.iterrows():

    if i % 10000 == 0:
        print(f"Processing row {i}")

    query = clean_text(row["QueryText"])
    answer = clean_text(row["KCCAns"])

    crop = clean_text(row.get("Crop", ""))
    season = clean_text(row.get("Season", ""))
    category = clean_text(row.get("Category", ""))
    state = clean_text(row.get("StateName", ""))
    district = clean_text(row.get("DistrictName", ""))

    content = f"""
Farmer Question: {query}

Agricultural Advice: {answer}

Crop: {crop}
Season: {season}
Category: {category}
State: {state}
District: {district}
"""

    documents.append(Document(page_content=content.strip()))

print("Documents prepared.")


# LOAD EMBEDDINGS
print("Loading embedding model...")

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)


# BUILD FAISS
print("Building FAISS index...")

vectorstore = None

for i in range(0, len(documents), BATCH_SIZE):

    batch_docs = documents[i:i+BATCH_SIZE]

    print(f"Embedding batch {i} → {i + len(batch_docs)}")

    if vectorstore is None:
        vectorstore = FAISS.from_documents(batch_docs, embeddings)
    else:
        vectorstore.add_documents(batch_docs)


# SAVE INDEX
vectorstore.save_local(SAVE_PATH)

print("✅ FAISS index built successfully.")