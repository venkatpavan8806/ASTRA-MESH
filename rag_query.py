import os
import re
# Allowed online access to download missing models

from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)

vectorstore = FAISS.load_local(
    BASE_DIR,
    embeddings,
    allow_dangerous_deserialization=True
)

print("FAISS vectorstore loaded.")


#Text cleaner
def clean_advice(text: str) -> str:
    if not text:
        return ""
    text = text.strip()
    text = re.sub(r'(?i)RECOMMENDED TO SPRAY',  'Spray',  text)
    text = re.sub(r'(?i)RECOMMENDED TO SOW',    'Sow',    text)
    text = re.sub(r'(?i)RECOMMENDED TO APPLY',  'Apply',  text)
    text = re.sub(r'(?i)RECOMMENDED TO USE',    'Use',    text)
    text = re.sub(r'(?i)RECOMMENDED TO',        '',       text)

    KEEP_UPPER = {'ML', 'KG', 'GM', 'PER', 'ACRE', 'LITRE', 'LITRES',
                  'GRAMS', 'GRAM', 'NPK', 'DAP', 'OR'}

    def title_word(m):
        w = m.group(0)
        if w in KEEP_UPPER or re.match(r'^\d+$', w):
            return w
        return w.title()

    text = re.sub(r'[A-Z]{2,}', title_word, text)
    text = re.sub(r'\s+', ' ', text).strip()
    if text and not text.endswith('.'):
        text += '.'
    return text


#Doc parser

def parse_doc(doc) -> dict:
    entry = {}
    for line in doc.page_content.split("\n"):
        line = line.strip()
        if line.startswith("Farmer Question:"):
            entry["question"] = line.replace("Farmer Question:", "").strip()
        elif line.startswith("Agricultural Advice:"):
            entry["advice"] = line.replace("Agricultural Advice:", "").strip()
        elif line.startswith("Crop:"):
            entry["crop"] = line.replace("Crop:", "").strip()
        elif line.startswith("Season:"):
            entry["season"] = line.replace("Season:", "").strip()
        elif line.startswith("Category:"):
            entry["category"] = line.replace("Category:", "").strip()
        elif line.startswith("State:"):
            entry["state"] = line.replace("State:", "").strip()
    return entry


#Season normalizer

SEASON_MAP = {
    "summer":  "JAYAD",
    "jayad":   "JAYAD",
    "zaid":    "JAYAD",
    "kharif":  "KHARIF",
    "khariff": "KHARIF",
    "monsoon": "KHARIF",
    "rabi":    "RABI",
    "winter":  "RABI",
}

def extract_season(query: str) -> str:
    q = query.lower()
    for word, season in SEASON_MAP.items():
        if word in q:
            return season
    return None


#Intent detection

CROP_KEYWORDS = {
    "crop", "crops", "grow", "grown", "suitable", "plant", "plants",
    "cultivate", "cultivation", "sow", "sowing", "soil", "black soil",
    "red soil", "sandy", "loamy", "which crop", "what crop", "variety",
    "field", "fields", "harvest", "khet"
}
PEST_KEYWORDS = {
    "pest", "pests", "insect", "insects", "disease", "diseases",
    "fungal", "blight", "wilt", "attack", "infestation", "bug", "bugs",
    "problem", "problems", "damage"
}
FERTILIZER_KEYWORDS = {
    "fertilizer", "fertiliser", "spray", "spraying", "dose", "dosage",
    "chemical", "pesticide", "herbicide", "fungicide", "nutrient",
    "urea", "dap", "npk", "treatment", "apply"
}
SEASON_CROP_KEYWORDS = {
    "season", "rabi", "kharif", "jayad", "summer", "winter",
    "monsoon", "zaid", "khariff", "grown in", "during", "in summer",
    "in winter", "in rabi", "in kharif"
}


def detect_intent(query: str) -> str:
    q = query.lower()
    words = set(q.split())

    if (words & SEASON_CROP_KEYWORDS) and any(k in q for k in [
        "crop", "grow", "plant", "field", "khet", "fasal", "grown", "cultivat"
    ]):
        return "season_crop"

    if words & PEST_KEYWORDS:
        return "pest"
    if words & CROP_KEYWORDS:
        return "crop"
    if words & FERTILIZER_KEYWORDS:
        return "fertilizer"
    if words & SEASON_CROP_KEYWORDS:
        return "season_crop"
    return "general"


#Retrieval

def retrieve_only(query: str, k: int = 8):
    return vectorstore.similarity_search(query, k=k)


#Answer generation

NGROK_BASE_URL = os.getenv("NGROK_BASE_URL", "https://e117-34-125-57-45.ngrok-free.app")

LLM_API_URL = f"{NGROK_BASE_URL}/generate"
TRANSLATE_API_URL = f"{NGROK_BASE_URL}/translate"
def translate_to_english(text: str) -> str:
    from modules.multilingual_handler import detect_language, translate_to_english as local_translate
    lang = detect_language(text)
    return local_translate(text, lang)


#Local generation (no Colab / ngrok needed)
#
# Order of attempts in generate_only():
#   1. Remote LLM at NGROK_BASE_URL (only if it responds; skipped for a while after a failure)
#   2. Local flan-t5 model, grounded on the retrieved documents
#   3. Best retrieved dataset answer (always available)

import time

LOCAL_LLM_NAME = os.getenv("LOCAL_LLM_NAME", "google/flan-t5-base")
_local_llm = None          # (tokenizer, model) once loaded
_local_llm_failed = False  # don't retry loading if it failed once
_remote_down_until = 0.0   # skip the remote LLM until this timestamp
REMOTE_RETRY_SECONDS = 300


def _get_local_llm():
    global _local_llm, _local_llm_failed
    if _local_llm is not None or _local_llm_failed:
        return _local_llm
    try:
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
        print(f"Loading local LLM ({LOCAL_LLM_NAME})...")
        tok = AutoTokenizer.from_pretrained(LOCAL_LLM_NAME)
        mdl = AutoModelForSeq2SeqLM.from_pretrained(LOCAL_LLM_NAME)
        mdl.eval()
        _local_llm = (tok, mdl)
        print("Local LLM ready.")
    except Exception as e:
        print(f"Local LLM unavailable: {e}")
        _local_llm_failed = True
    return _local_llm


def _retrieval_answer(docs) -> str:
    """Best answer straight from the dataset (top FAISS hit that has advice)."""
    for d in docs:
        entry = parse_doc(d)
        advice = clean_advice(entry.get("advice", ""))
        if advice and len(advice) > 3:
            return advice
    return "I could not find relevant information. Please try a different question."


def _local_generate(query: str, docs) -> str | None:
    llm = _get_local_llm()
    if llm is None:
        return None
    tok, mdl = llm

    facts = []
    for d in docs[:4]:
        entry = parse_doc(d)
        advice = clean_advice(entry.get("advice", ""))
        if not advice:
            continue
        crop = entry.get("crop", "")
        facts.append(f"{crop}: {advice}" if crop else advice)
    if not facts:
        return None

    prompt = (
        "Answer the farmer's question using only the context below. "
        "Give clear, practical advice.\n\n"
        "Context:\n" + "\n".join(f"- {f}" for f in facts) +
        f"\n\nQuestion: {query}\n\nAnswer:"
    )

    import torch
    inputs = tok(prompt, return_tensors="pt", truncation=True, max_length=512)
    with torch.no_grad():
        out = mdl.generate(**inputs, max_new_tokens=128, num_beams=3,
                           no_repeat_ngram_size=3, early_stopping=True)
    text = tok.decode(out[0], skip_special_tokens=True).strip()
    if len(text) < 15:
        return None
    return text


def generate_only(query: str, docs) -> str:
    global _remote_down_until
    import httpx

    original_query = query
    query = translate_to_english(query)

    print("Original Query:", original_query)
    print("Translated Query:", query)

    if not docs:
        return "I could not find relevant information. Please try a different question."

    context_lines = []

    for d in docs:
        context_lines.append(d.page_content.strip())

    context_text = "\n\n---\n\n".join(context_lines)

    # 1. Remote LLM (Colab/ngrok), only if configured and not recently down
    if os.getenv("NGROK_BASE_URL") and time.time() >= _remote_down_until:
        try:
            response = httpx.post(
                LLM_API_URL,
                json={"query": query, "context": context_text},
                timeout=httpx.Timeout(120.0, connect=3.0)
            )
            response.raise_for_status()
            answer = response.json().get("answer")
            if answer:
                return answer
        except Exception as e:
            print(f"Remote LLM unavailable ({type(e).__name__}); using local generation.")
            _remote_down_until = time.time() + REMOTE_RETRY_SECONDS

    # 2. Local flan-t5, grounded on retrieved docs
    try:
        answer = _local_generate(query, docs)
        if answer:
            return answer
    except Exception as e:
        print(f"Local generation error: {e}")

    # 3. Plain retrieval answer from the dataset
    return _retrieval_answer(docs)