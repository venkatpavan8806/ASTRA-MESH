import os
import sys
import logging
import tempfile
import uuid
import whisper
from gtts import gTTS

logger = logging.getLogger(__name__)

# Add project base directory to PATH for local ffmpeg.exe
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in os.environ["PATH"]:
    os.environ["PATH"] += os.pathsep + BASE_DIR

_whisper_model = None

def get_whisper_model():
    """
    Lazy-loads and caches the Whisper model to avoid high latency on startup
    or reloading.
    """
    global _whisper_model
    if _whisper_model is None:
        try:
            logger.info("[voice_handler] Loading Whisper 'base' model...")
            # Automatically uses CUDA if available, else CPU
            _whisper_model = whisper.load_model("base")
            logger.info("[voice_handler] Whisper model loaded successfully.")
        except Exception as e:
            logger.error(f"[voice_handler] Failed to load Whisper model: {e}")
            raise e
    return _whisper_model

def transcribe_audio_file(file_path: str) -> dict:
    """
    Accepts an audio file path, transcribes it using Whisper base model,
    detects language of the transcribed text, and translates to English.
    
    Args:
        file_path (str): Path to the input audio file (mp3, wav, ogg, etc.)
        
    Returns:
        dict: {
            "transcribed_text": "...",
            "detected_language": "...",
            "english_query": "..."
        }
    """
    if not os.path.exists(file_path):
        logger.error(f"[voice_handler] Audio file not found at path: {file_path}")
        return {
            "transcribed_text": "",
            "detected_language": "en",
            "english_query": ""
        }

    try:
        logger.info(f"[voice_handler] Processing audio file for transcription: {file_path}")
        model = get_whisper_model()
        
        # Run Whisper transcription
        result = model.transcribe(file_path)
        text = result.get("text", "").strip()
        whisper_lang = result.get("language", "en")
        
        if not text:
            logger.warning(f"[voice_handler] Empty transcription from file: {file_path}")
            return {
                "transcribed_text": "",
                "detected_language": "en",
                "english_query": ""
            }
            
        logger.info(f"[voice_handler] Whisper transcription text: '{text}' (Whisper detected language: '{whisper_lang}')")
        
        # Whisper language normalization map
        lang_map = {
            "hindi": "hi", "hi": "hi",
            "telugu": "te", "te": "te",
            "tamil": "ta", "ta": "ta",
            "kannada": "kn", "kn": "kn",
            "marathi": "mr", "mr": "mr",
            "bengali": "bn", "bn": "bn",
            "punjabi": "pa", "pa": "pa",
            "english": "en", "en": "en"
        }
        
        detected_lang = lang_map.get(whisper_lang.lower(), "en")
        
        # Check text via script-based language detector in multilingual_handler if Whisper returned English
        # but the text contains Indic script characters, or if Whisper language is not supported.
        from modules.multilingual_handler import detect_language, translate_to_english
        
        text_detected_lang = detect_language(text)
        
        # If text detection gives a supported Indic language but Whisper detected English/Unsupported, trust the text script
        if detected_lang == "en" and text_detected_lang != "en":
            logger.info(f"[voice_handler] Whisper detected 'en', but script analysis detected '{text_detected_lang}'. Using '{text_detected_lang}'.")
            detected_lang = text_detected_lang
        elif detected_lang != "en" and text_detected_lang != "en" and detected_lang != text_detected_lang:
            logger.info(f"[voice_handler] Whisper detected '{detected_lang}', text script analysis detected '{text_detected_lang}'. Trusting Whisper.")
            
        # Translate query to English
        english_query = translate_to_english(text, detected_lang)
        
        return {
            "transcribed_text": text,
            "detected_language": detected_lang,
            "english_query": english_query
        }
        
    except Exception as e:
        logger.error(f"[voice_handler] Error transcribing/translating audio file: {e}")
        return {
            "transcribed_text": "",
            "detected_language": "en",
            "english_query": ""
        }

def generate_voice_reply(text: str, lang: str, output_dir: str = None) -> str:
    """
    Converts final translated response text back to audio in the detected language.
    
    Args:
        text (str): Response text to convert to speech
        lang (str): Language code (e.g. 'hi', 'te', 'ta', 'en')
        output_dir (str, optional): Directory to save the generated audio. Defaults to static/audio.
        
    Returns:
        str: Absolute path to the generated MP3 file, or empty string on failure.
    """
    if not text or not text.strip():
        logger.warning("[voice_handler] Empty text provided for voice reply.")
        return ""

    # Setup output directory
    if output_dir is None:
        output_dir = os.path.join(BASE_DIR, "static", "audio")
    
    try:
        os.makedirs(output_dir, exist_ok=True)
    except Exception as e:
        logger.error(f"[voice_handler] Failed to create output directory {output_dir}: {e}")
        output_dir = tempfile.gettempdir()
        
    filename = f"reply_{uuid.uuid4().hex}.mp3"
    file_path = os.path.join(output_dir, filename)

    try:
        logger.info(f"[voice_handler] Generating gTTS audio for language '{lang}'...")
        # Initialize Google Text-to-Speech
        tts = gTTS(text=text, lang=lang, slow=False)
        tts.save(file_path)
        logger.info(f"[voice_handler] Voice reply saved to: {file_path}")
        return file_path
    except Exception as e:
        logger.error(f"[voice_handler] Error generating voice reply via gTTS for '{lang}': {e}")
        
        # Fallback to English TTS if target language fails
        if lang != "en":
            logger.info("[voice_handler] Attempting fallback to English TTS...")
            try:
                fallback_path = os.path.join(output_dir, f"reply_fallback_{uuid.uuid4().hex}.mp3")
                tts = gTTS(text=text, lang="en", slow=False)
                tts.save(fallback_path)
                logger.info(f"[voice_handler] Fallback Voice reply saved to: {fallback_path}")
                return fallback_path
            except Exception as fe:
                logger.error(f"[voice_handler] Fallback TTS failed: {fe}")
                
        return ""
