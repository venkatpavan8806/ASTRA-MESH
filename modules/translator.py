# Backward compatibility wrapper for the new robust local multilingual_handler
import logging
from modules.multilingual_handler import (
    detect_language as robust_detect_language,
    translate_to_english as robust_translate_to_english,
    translate_from_english as robust_translate_from_english
)

logger = logging.getLogger(__name__)

SUPPORTED_LANGUAGES = {"hi", "ta", "te", "en", "kn", "mr", "bn", "pa"}

def detect_language(text: str) -> str:
    """
    Wrapper for robust language detection.
    """
    return robust_detect_language(text)

def translate_to_english(text: str, src_lang: str) -> str:
    """
    Wrapper for robust local translation to English.
    """
    return robust_translate_to_english(text, src_lang)

def translate_from_english(text: str, target_lang: str) -> str:
    """
    Wrapper for robust local translation from English.
    """
    return robust_translate_from_english(text, target_lang)