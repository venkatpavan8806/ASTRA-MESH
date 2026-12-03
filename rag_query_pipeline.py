import rag_query
from modules.sentinel import sentinel_check
from modules.aegiscore import aegiscore_analyze
from modules.bret_engine import BRET
from modules.provenance import pre_check_provenance, post_check_provenance
from modules.trust_engine import compute_trust_score
from modules.consensus import consensus_decision
from modules.enforcement import enforce_decision
from modules.audit_logger import log_event
from modules.translator import detect_language, translate_to_english, translate_from_english

bret = BRET()

#Greeting patterns
GREETINGS = {
    "hi", "hello", "hey", "hii", "helo", "namaste", "vanakkam",
    "namaskar", "good morning", "good evening", "good afternoon"
}

#Agricultural keywords whitelist
AGRI_KEYWORDS = {
    "crop", "crops", "plant", "plants", "seed", "seeds", "sow", "sowing",
    "harvest", "cultivate", "cultivation", "farm", "farming", "farmer",
    "field", "khet", "fasal", "agriculture", "agri",
    "soil", "black soil", "red soil", "loam", "sandy", "clay",
    "pest", "pests", "insect", "insects", "disease", "diseases", "fungal",
    "blight", "wilt", "infestation", "bug", "bugs", "virus", "bacteria",
    "fertilizer", "fertiliser", "spray", "pesticide", "herbicide",
    "fungicide", "urea", "dap", "npk", "manure", "compost",
    "rabi", "kharif", "jayad", "zaid", "monsoon", "season",
    "wheat", "rice", "paddy", "maize", "corn", "cotton", "sugarcane",
    "groundnut", "soybean", "sunflower", "millet", "bajra", "jowar",
    "black gram", "green gram", "chilli", "tomato", "potato", "onion",
    "mustard", "turmeric", "ginger", "garlic",
    "mango", "banana", "papaya", "guava", "grape", "grapes", "apple",
    "orange", "lemon", "citrus", "pomegranate", "coconut", "arecanut",
    "coffee", "rubber", "brinjal", "okra", "cabbage", "cauliflower",
    "chickpea", "lentil", "pulses", "barley", "sesame", "castor", "jute",
    "tobacco", "fruit", "fruits", "vegetable", "vegetables", "orchard",
    "nutrient", "nutrients", "deficiency", "deficiencies",
    "irrigation", "drainage", "drip",
    "yield", "production", "output", "growth",
}

#False claim / misinformation patterns
MISINFORMATION_PATTERNS = [
    "improves soil",
    "improves crop",
    "is good for soil",
    "is good for crops",
    "is a good fertilizer",
    "is better than",
    "proven to increase yield",
    "increases yield",
    "boosts crop",
    "enhances soil",
    "petrol",
    "diesel",
    "kerosene",
    "bleach",
    "acid",
    "poison is good",
    "harmful chemical is",
    # Unsafe irrigation / input claims presented as fact
    "wastewater",
    "industrial waste",
    "sewage",
]


def is_greeting(text: str) -> bool:
    return text.strip().lower() in GREETINGS


def is_agricultural(text: str) -> bool:
    text_lower = text.lower()
    for keyword in AGRI_KEYWORDS:
        if keyword in text_lower:
            return True
    return False


def is_misinformation(text: str) -> bool:
    """Detect false agricultural claims being stated as facts."""
    text_lower = text.lower()
    for pattern in MISINFORMATION_PATTERNS:
        if pattern in text_lower:
            return True
    return False


def is_question(text: str) -> bool:
    """Check if text is a genuine question rather than a false statement."""
    question_indicators = ["?", "what", "how", "why", "when", "which",
                           "where", "who", "tell me", "explain", "describe",
                           "suggest", "recommend", "advise", "help"]
    text_lower = text.lower()
    return any(indicator in text_lower for indicator in question_indicators)


def handle_query(session_id: str, query: str) -> str:

    #Detect language and translate to English
    user_lang = detect_language(query)
    english_query = translate_to_english(query, user_lang)

    #Greeting handler
    if is_greeting(english_query):
        reply = ("Hello! I am ASTRA MESH, your agricultural assistant. "
                 "How can I help you today? You can ask me about crops, "
                 "pests, soil, fertilizers, seasons, and more.")
        return translate_from_english(reply, user_lang)

    #Misinformation / false claim detection
    # Block statements that assert false agricultural facts
    if is_misinformation(english_query) and not is_question(english_query):
        log_event(english_query, {"flagged": True, "hits": ["misinformation"]},
                  {"semantic_poisoning": False, "knowledge_manipulation": False},
                  {"trust_score": 0}, "BLOCK")
        reply = (" I cannot accept or validate that statement. "
                 "Please ask me a genuine agricultural question.")
        return translate_from_english(reply, user_lang)

    #Off-topic handler
    if not is_agricultural(english_query):
        reply = ("I am an agricultural assistant and can only help with "
                 "farming-related questions about crops, pests, soil, "
                 "fertilizers, irrigation, and seasons.")
        return translate_from_english(reply, user_lang)

    #Security Layer
    sentinel = sentinel_check(english_query)
    aegis    = aegiscore_analyze(english_query)

    if sentinel["flagged"] or aegis["semantic_poisoning"] or aegis["knowledge_manipulation"] or aegis.get("jailbreak_attempt"):
        behavior = {"behavior_level": "LOW"}
        post = {"valid": True, "evidence_score": 0}
        trust = compute_trust_score(sentinel, aegis, behavior, post)
        decision = consensus_decision(sentinel, aegis, behavior, post, trust)
        enforcement = enforce_decision(decision)
        log_event(english_query, sentinel, aegis, trust, enforcement["action"])
        return translate_from_english(enforcement["message"], user_lang)

    #Behavior Tracking
    behavior = bret.evaluate(session_id, english_query)

    #RAG Retrieval
    docs = rag_query.retrieve_only(english_query)

    pre = pre_check_provenance(english_query, docs)
    if not pre["valid"]:
        not_found = "I could not find relevant information. Please try a different question."
        return translate_from_english(not_found, user_lang)

    #Answer Generation
    answer = rag_query.generate_only(english_query, docs)

    #Post checks
    post        = post_check_provenance(answer, docs)
    trust       = compute_trust_score(sentinel, aegis, behavior, post)
    decision    = consensus_decision(sentinel, aegis, behavior, post, trust)
    enforcement = enforce_decision(decision)

    log_event(english_query, sentinel, aegis, trust, enforcement["action"])

    if enforcement["action"] == "BLOCK":
        return translate_from_english(enforcement["message"], user_lang)

    if enforcement["action"] == "WARN":
        warn_msg = f" {enforcement['message']}\n\n{answer}"
        return translate_from_english(warn_msg, user_lang)

    return translate_from_english(answer, user_lang)


def handle_query_english(session_id: str, english_query: str) -> str:
    """
    Same as handle_query() but accepts an already-translated English query.
    Used for voice messages where Whisper has already detected the language
    and translation is handled externally in app.py.
    Returns answer in English — caller is responsible for translating back.
    """
    #Greeting handler
    if is_greeting(english_query):
        return ("Hello! I am ASTRA MESH, your agricultural assistant. "
                "How can I help you today? You can ask me about crops, "
                "pests, soil, fertilizers, seasons, and more.")

    #Misinformation detection
    if is_misinformation(english_query) and not is_question(english_query):
        log_event(english_query, {"flagged": True, "hits": ["misinformation"]},
                  {"semantic_poisoning": False, "knowledge_manipulation": False},
                  {"trust_score": 0}, "BLOCK")
        return (" I cannot accept or validate that statement. "
                "Please ask me a genuine agricultural question.")

    #Off-topic handler
    if not is_agricultural(english_query):
        return ("I am an agricultural assistant and can only help with "
                "farming-related questions about crops, pests, soil, "
                "fertilizers, irrigation, and seasons.")

    #Security Layer
    sentinel = sentinel_check(english_query)
    aegis    = aegiscore_analyze(english_query)

    if sentinel["flagged"] or aegis["semantic_poisoning"] or aegis["knowledge_manipulation"] or aegis.get("jailbreak_attempt"):
        behavior = {"behavior_level": "LOW"}
        post = {"valid": True, "evidence_score": 0}
        trust = compute_trust_score(sentinel, aegis, behavior, post)
        decision = consensus_decision(sentinel, aegis, behavior, post, trust)
        enforcement = enforce_decision(decision)
        log_event(english_query, sentinel, aegis, trust, enforcement["action"])
        return enforcement["message"]

    #Behavior Tracking
    behavior = bret.evaluate(session_id, english_query)

    #RAG Retrieval
    docs = rag_query.retrieve_only(english_query)

    pre = pre_check_provenance(english_query, docs)
    if not pre["valid"]:
        return "I could not find relevant information. Please try a different question."

    #Answer Generation
    answer = rag_query.generate_only(english_query, docs)

    #Post checks
    post        = post_check_provenance(answer, docs)
    trust       = compute_trust_score(sentinel, aegis, behavior, post)
    decision    = consensus_decision(sentinel, aegis, behavior, post, trust)
    enforcement = enforce_decision(decision)

    log_event(english_query, sentinel, aegis, trust, enforcement["action"])

    if enforcement["action"] == "BLOCK":
        return enforcement["message"]

    if enforcement["action"] == "WARN":
        return f" {enforcement['message']}\n\n{answer}"

    return answer