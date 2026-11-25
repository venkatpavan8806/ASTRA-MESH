
import os
import json
import time
import logging
import threading

from functools import lru_cache
from langdetect import detect_langs, LangDetectException, DetectorFactory
from deep_translator import GoogleTranslator
from deep_translator.exceptions import TooManyRequests


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

DetectorFactory.seed = 0

logger = logging.getLogger("multilingual_handler")

SUPPORTED_LANGUAGES = {
    "en", "hi", "te", "ta", "kn", "mr", "bn", "pa"
}

LANGUAGE_NAMES = {
    "en": "English",
    "hi": "Hindi",
    "te": "Telugu",
    "ta": "Tamil",
    "kn": "Kannada",
    "mr": "Marathi",
    "bn": "Bengali",
    "pa": "Punjabi"
}

# Cache will always be stored in the project root.
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_FILE = os.path.join(PROJECT_DIR, "translation_cache.json")

TRANSLATE_DELAY = 3.0
MAX_RETRIES = 5

_translation_lock = threading.Lock()
_cache_lock = threading.RLock()
_last_translation_time = 0.0


# --------------------------------------------------
# LOAD CACHE
# --------------------------------------------------

def load_translation_cache():

    if not os.path.exists(CACHE_FILE):
        return {}

    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        if isinstance(data, dict):
            logger.info("Loaded %d cached translations", len(data))
            return data

    except (json.JSONDecodeError, OSError) as error:
        logger.error("Cache loading error: %s", error)

    return {}


_DISK_CACHE = load_translation_cache()


# --------------------------------------------------
# SAVE CACHE
# --------------------------------------------------

def save_translation_cache():

    with _cache_lock:

        snapshot = dict(_DISK_CACHE)
        temp_file = CACHE_FILE + ".tmp"

        try:
            with open(temp_file, "w", encoding="utf-8") as file:
                json.dump(
                    snapshot,
                    file,
                    ensure_ascii=False,
                    indent=2
                )

            os.replace(temp_file, CACHE_FILE)

        except OSError as error:
            logger.error("Cache saving error: %s", error)


# --------------------------------------------------
# LANGUAGE DETECTION
# --------------------------------------------------

def detect_language(text):

    if not text or not text.strip():
        return "en"

    text = text.strip()

    # Telugu
    if any('\u0C00' <= c <= '\u0C7F' for c in text):
        return "te"

    # Tamil
    if any('\u0B80' <= c <= '\u0BFF' for c in text):
        return "ta"

    # Kannada
    if any('\u0C80' <= c <= '\u0CFF' for c in text):
        return "kn"

    # Bengali
    if any('\u0980' <= c <= '\u09FF' for c in text):
        return "bn"

    # Punjabi
    if any('\u0A00' <= c <= '\u0A7F' for c in text):
        return "pa"

    # Hindi / Marathi
    if any('\u0900' <= c <= '\u097F' for c in text):

        try:
            detected = detect_langs(text)

            if detected:
                language = detected[0].lang

                if language in ("hi", "mr"):
                    return language

        except LangDetectException:
            pass

        return "hi"

    try:
        detected = detect_langs(text)

        if detected and detected[0].prob >= 0.5:
            language = detected[0].lang

            if language in SUPPORTED_LANGUAGES:
                return language

    except LangDetectException:
        pass

    return "en"


# --------------------------------------------------
# REQUEST THROTTLING
# --------------------------------------------------

def wait_for_translation_slot():

    global _last_translation_time

    with _translation_lock:

        elapsed = time.monotonic() - _last_translation_time
        remaining = TRANSLATE_DELAY - elapsed

        if remaining > 0:
            time.sleep(remaining)

        _last_translation_time = time.monotonic()


# --------------------------------------------------
# TRANSLATION WITH CACHE
# --------------------------------------------------

@lru_cache(maxsize=1000)
def translate_cached(text, src, tgt):

    if not text:
        return text

    if src == tgt:
        return text

    key = f"{src}>{tgt}|{text}"

    # Check disk cache
    with _cache_lock:

        if key in _DISK_CACHE:
            logger.info("Cache hit: %s -> %s", src, tgt)
            return _DISK_CACHE[key]

    wait = 60

    for attempt in range(1, MAX_RETRIES + 1):

        try:

            wait_for_translation_slot()

            translated = GoogleTranslator(
                source=src,
                target=tgt
            ).translate(text)

            if not translated or not translated.strip():
                raise ValueError("Empty translation")

            with _cache_lock:
                _DISK_CACHE[key] = translated
                save_translation_cache()

            logger.info("Translation successful: %s -> %s", src, tgt)

            return translated

        except TooManyRequests:

            logger.warning(
                "Rate limited: attempt %d/%d",
                attempt,
                MAX_RETRIES
            )

            if attempt < MAX_RETRIES:
                logger.warning("Waiting %d seconds", wait)
                time.sleep(wait)
                wait = min(wait * 2, 300)

        except Exception as error:

            logger.error("Translation failed: %s", error)

            if attempt < MAX_RETRIES:
                logger.warning("Waiting %d seconds before retry", wait)
                time.sleep(wait)
                wait = min(wait * 2, 300)
            else:
                break

    # Graceful fallback: return original text instead of crashing
    logger.warning(
        "Translation unavailable after %d attempts: %s -> %s. "
        "Returning original text.",
        MAX_RETRIES, src, tgt
    )
    return text


# --------------------------------------------------
# INPUT TRANSLATION
# --------------------------------------------------

def translate_to_english(text, source_language):

    if not text:
        return text

    if source_language == "en":
        return text

    if source_language not in SUPPORTED_LANGUAGES:
        logger.warning("Unsupported language: %s. Returning original.", source_language)
        return text

    try:
        return translate_cached(text, source_language, "en")
    except Exception as e:
        logger.error("translate_to_english failed: %s. Returning original.", e)
        return text


# --------------------------------------------------
# OUTPUT TRANSLATION
# --------------------------------------------------

def translate_from_english(text, target_language):

    if not text:
        return text

    if target_language == "en":
        return text

    if target_language not in SUPPORTED_LANGUAGES:
        logger.warning("Unsupported language: %s. Returning English.", target_language)
        return text

    try:
        return translate_cached(text, "en", target_language)
    except Exception as e:
        logger.error("translate_from_english failed: %s. Returning English.", e)
        return text


# --------------------------------------------------
# PROCESS INPUT
# --------------------------------------------------

def process_input_query(user_query):

    if not user_query or not user_query.strip():

        return {
            "english_query": "",
            "reply_language": "en"
        }

    language = detect_language(user_query)

    logger.info(
        "Detected language: %s",
        LANGUAGE_NAMES.get(language, language)
    )

    english_query = translate_to_english(
        user_query,
        language
    )

    return {
        "english_query": english_query,
        "reply_language": language
    }


# --------------------------------------------------
# PROCESS OUTPUT
# --------------------------------------------------

def process_output_response(response, reply_language):

    if not response:
        return response

    if reply_language not in SUPPORTED_LANGUAGES:
        reply_language = "en"

    return translate_from_english(
        response,
        reply_language
    )
