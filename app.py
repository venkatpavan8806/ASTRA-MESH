import os
import logging
import httpx
import asyncio
import tempfile
import uuid

from fastapi import FastAPI, Request, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel
from dotenv import load_dotenv

from rag_query_pipeline import handle_query_english
from dataset_integrity import verify_dataset_integrity
from modules.multilingual_handler import (
    process_input_query,
    process_output_response,
    translate_to_english,
    translate_from_english,
)

# --------------------------------------------------
# ENVIRONMENT AND CONFIGURATION
# --------------------------------------------------

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Point Whisper to local ffmpeg
os.environ["PATH"] += os.pathsep + BASE_DIR

WHATSAPP_ACCESS_TOKEN = (
    os.getenv("WHATSAPP_ACCESS_TOKEN")
    or os.getenv("WHATSAPP_TOKEN")
)
WHATSAPP_PHONE_NUMBER_ID = (
    os.getenv("WHATSAPP_PHONE_NUMBER_ID")
    or os.getenv("WHATSAPP_PHONE_ID")
)
WHATSAPP_VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger(__name__)

# --------------------------------------------------
# FASTAPI APP
# --------------------------------------------------

app = FastAPI(title="ASTRA MESH - Agricultural AI Assistant")

STATIC_DIR = os.path.join(BASE_DIR, "static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


# --------------------------------------------------
# STARTUP CHECK
# --------------------------------------------------

@app.on_event("startup")
def startup_check():
    print("\nRunning dataset integrity check...")
    result = verify_dataset_integrity()
    print(result["message"])

    if result["status"] == "TAMPERED":
        print("WARNING: Dataset has been tampered with! Proceed with caution.")
    elif result["status"] == "OK":
        print("Dataset is clean and verified.")
    elif result["status"] == "SKIP":
        print("Hash file missing — place dataset_hashes.json in root folder.")

    if not WHATSAPP_ACCESS_TOKEN:
        print("WHATSAPP_ACCESS_TOKEN not set — WhatsApp integration disabled.")
    else:
        print("WhatsApp integration is active.")

    print()


# --------------------------------------------------
# WEB CHAT ENDPOINTS
# --------------------------------------------------

@app.get("/")
def root():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


class ChatRequest(BaseModel):
    message: str


@app.post("/chat")
def chat(req: ChatRequest, request: Request):
    session_id = request.headers.get("X-Session-ID", str(uuid.uuid4()))

    # Translate the user's message into English for the RAG pipeline.
    try:
        result = process_input_query(req.message)
        english_query = result["english_query"]
        reply_language = result["reply_language"]
    except RuntimeError as error:
        logger.error("Input translation failed: %s", error)
        raise HTTPException(
            status_code=503,
            detail=(
                "Translation service is temporarily unavailable. "
                "Please try again or ask your question in English."
            )
        )

    # Generate the answer using the English-only RAG entry point.
    try:
        english_reply = handle_query_english(
            session_id=session_id,
            english_query=english_query
        )
    except Exception as error:
        logger.exception("RAG query failed: %s", error)
        raise HTTPException(
            status_code=500,
            detail="Sorry, I encountered an error while processing your question."
        )

    # Translate the answer back into the user's language.
    try:
        reply = process_output_response(english_reply, reply_language)
    except RuntimeError as error:
        logger.error("Output translation failed: %s", error)
        raise HTTPException(
            status_code=503,
            detail=(
                "Your question was processed, but translation of the answer "
                "is temporarily unavailable. Please try again or ask in English."
            )
        )

    # Generate speech in the same language. TTS failure should not break text chat.
    audio_url = ""
    try:
        from modules.voice_handler import generate_voice_reply

        audio_file_path = generate_voice_reply(reply, reply_language)
        if audio_file_path:
            audio_url = f"/static/audio/{os.path.basename(audio_file_path)}"
    except Exception as error:
        logger.warning("TTS generation failed: %s", error)

    return {
        "reply": reply,
        "audio_url": audio_url,
        "detected_language": reply_language
    }


# --------------------------------------------------
# WEB VOICE CHAT
# --------------------------------------------------

@app.post("/voice-chat")
async def voice_chat(request: Request, file: UploadFile = File(...)):
    session_id = request.headers.get("X-Session-ID", str(uuid.uuid4()))

    tmp_path = None

    try:
        # Save uploaded audio temporarily.
        suffix = os.path.splitext(file.filename or "")[1] or ".webm"

        with tempfile.NamedTemporaryFile(
            suffix=suffix,
            delete=False
        ) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        from modules.voice_handler import (
            transcribe_audio_file,
            generate_voice_reply
        )

        result = transcribe_audio_file(tmp_path)

        transcribed_text = result.get("transcribed_text", "").strip()
        detected_language = result.get("detected_language", "en")

        if not transcribed_text:
            return {
                "transcribed_text": "",
                "reply": (
                    "Sorry, I could not understand your voice message. "
                    "Please speak clearly or type your question."
                ),
                "audio_url": "",
                "detected_language": "en"
            }

        # Translate the transcription using the common multilingual handler.
        try:
            english_query = translate_to_english(
                transcribed_text,
                detected_language
            )
        except RuntimeError as error:
            logger.error("Voice input translation failed: %s", error)
            raise HTTPException(
                status_code=503,
                detail=(
                    "Translation service is temporarily unavailable. "
                    "Please try again or ask in English."
                )
            )

        english_reply = handle_query_english(
            session_id=session_id,
            english_query=english_query
        )

        try:
            reply = translate_from_english(
                english_reply,
                detected_language
            )
        except RuntimeError as error:
            logger.error("Voice output translation failed: %s", error)
            raise HTTPException(
                status_code=503,
                detail=(
                    "Your question was processed, but translation of the "
                    "answer is temporarily unavailable."
                )
            )

        audio_url = ""
        try:
            audio_file_path = generate_voice_reply(reply, detected_language)
            if audio_file_path:
                audio_url = f"/static/audio/{os.path.basename(audio_file_path)}"
        except Exception as error:
            logger.warning("Voice reply generation failed: %s", error)

        return {
            "transcribed_text": transcribed_text,
            "reply": reply,
            "audio_url": audio_url,
            "detected_language": detected_language
        }

    except HTTPException:
        raise
    except Exception as error:
        logger.exception("Voice chat endpoint error: %s", error)
        return {
            "transcribed_text": "",
            "reply": "Sorry, I encountered an error. Please try again.",
            "audio_url": "",
            "detected_language": "en"
        }

    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError as error:
                logger.warning("Could not remove temporary audio file: %s", error)

        await file.close()


# --------------------------------------------------
# WHATSAPP HELPERS
# --------------------------------------------------

async def send_whatsapp_message(
    to: str,
    message: str,
    retries: int = 3
) -> bool:
    """Send a WhatsApp text message via Cloud API with retry."""

    if not WHATSAPP_ACCESS_TOKEN or not WHATSAPP_PHONE_NUMBER_ID:
        logger.error("WhatsApp credentials are not configured.")
        return False

    url = (
        f"https://graph.facebook.com/v18.0/"
        f"{WHATSAPP_PHONE_NUMBER_ID}/messages"
    )

    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": message}
    }

    for attempt in range(1, retries + 1):
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    url,
                    headers=headers,
                    json=payload
                )

            if response.status_code == 200:
                logger.info("Message sent to %s", to)
                return True

            logger.warning(
                "WhatsApp attempt %d/%d failed: %s %s",
                attempt,
                retries,
                response.status_code,
                response.text
            )

        except httpx.RequestError as error:
            logger.error(
                "WhatsApp network error on attempt %d/%d: %s",
                attempt,
                retries,
                error
            )

        if attempt < retries:
            await asyncio.sleep(1.5 * attempt)

    logger.error("Failed to send WhatsApp message to %s", to)
    return False


async def download_whatsapp_audio(media_id: str) -> bytes | None:
    """
    Download audio from WhatsApp:
    1. Resolve the media ID to a download URL.
    2. Download the audio bytes.
    """

    if not WHATSAPP_ACCESS_TOKEN:
        logger.error("WhatsApp access token is not configured.")
        return None

    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}"
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"https://graph.facebook.com/v18.0/{media_id}",
                headers=headers
            )

        if response.status_code != 200:
            logger.error("Failed to get WhatsApp media URL: %s", response.text)
            return None

        media_url = response.json().get("url")

        if not media_url:
            logger.error("No media URL in WhatsApp response.")
            return None

        async with httpx.AsyncClient(timeout=30.0) as client:
            audio_response = await client.get(
                media_url,
                headers=headers
            )

        if audio_response.status_code == 200:
            logger.info(
                "WhatsApp audio downloaded (%d bytes)",
                len(audio_response.content)
            )
            return audio_response.content

        logger.error(
            "Failed to download WhatsApp audio: %s",
            audio_response.status_code
        )
        return None

    except Exception as error:
        logger.exception("WhatsApp audio download error: %s", error)
        return None


def transcribe_audio(
    audio_bytes: bytes
) -> tuple[str, str] | tuple[None, None]:
    """
    Transcribe audio bytes using Whisper.
    Returns (transcribed_text, detected_language_code).
    """

    tmp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".ogg",
            delete=False
        ) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name

        logger.info("Transcribing WhatsApp audio.")

        from modules.voice_handler import get_whisper_model

        model = get_whisper_model()
        result = model.transcribe(tmp_path)

        text = result.get("text", "").strip()
        language = result.get("language", "en")

        language_map = {
            "hindi": "hi", "hi": "hi",
            "tamil": "ta", "ta": "ta",
            "telugu": "te", "te": "te",
            "kannada": "kn", "kn": "kn",
            "marathi": "mr", "mr": "mr",
            "bengali": "bn", "bn": "bn",
            "punjabi": "pa", "pa": "pa",
            "english": "en", "en": "en"
        }

        language = language_map.get(language.lower(), "en")

        logger.info("WhatsApp audio transcribed (language=%s)", language)

        return (text, language) if text else (None, None)

    except Exception as error:
        logger.exception("Audio transcription error: %s", error)
        return None, None

    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def extract_message(data: dict) -> tuple:
    """
    Extract sender, message content and message type from a WhatsApp webhook.
    Returns (sender, content, msg_type).
    """

    try:
        value = data["entry"][0]["changes"][0]["value"]

        if "messages" not in value:
            return None, None, None

        message = value["messages"][0]
        sender = message["from"]
        msg_type = message.get("type")

        if msg_type == "text":
            text = message["text"]["body"].strip()
            return sender, text, "text"

        if msg_type in ("audio", "voice"):
            media_object = message.get(
                "audio",
                message.get("voice", {})
            )
            media_id = media_object.get("id")

            if media_id:
                return sender, media_id, "audio"

        else:
            logger.info("Ignored WhatsApp message type: %s", msg_type)

        return None, None, None

    except (KeyError, IndexError, TypeError) as error:
        logger.warning("Could not extract WhatsApp message: %s", error)
        return None, None, None


# --------------------------------------------------
# WHATSAPP WEBHOOK ENDPOINTS
# --------------------------------------------------

@app.get("/whatsapp")
@app.get("/webhook/whatsapp")
async def whatsapp_verify(request: Request):
    """Meta webhook verification endpoint."""

    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if mode == "subscribe" and token == WHATSAPP_VERIFY_TOKEN:
        logger.info("WhatsApp webhook verified.")
        return PlainTextResponse(content=challenge or "", status_code=200)

    logger.warning("WhatsApp webhook verification failed.")
    raise HTTPException(status_code=403, detail="Verification failed")


@app.post("/whatsapp")
@app.post("/webhook/whatsapp")
async def whatsapp_webhook(request: Request):
    """
    Receive WhatsApp text or voice messages and send an AI response.
    Returns HTTP 200 to Meta after processing the webhook payload.
    """

    try:
        data = await request.json()
    except Exception as error:
        logger.error("Failed to parse WhatsApp webhook JSON: %s", error)
        return {"status": "ok"}

    sender, content, msg_type = extract_message(data)

    if not sender or not content:
        return {"status": "ok"}

    if not WHATSAPP_ACCESS_TOKEN or not WHATSAPP_PHONE_NUMBER_ID:
        logger.error("WhatsApp credentials are not configured.")
        return {"status": "ok"}

    # --------------------------------------------------
    # WHATSAPP VOICE MESSAGE
    # --------------------------------------------------

    if msg_type == "audio":
        logger.info("WhatsApp voice message received from %s", sender)

        audio_bytes = await download_whatsapp_audio(content)

        if not audio_bytes:
            await send_whatsapp_message(
                sender,
                "Sorry, I could not download your voice message. "
                "Please try again or type your question."
            )
            return {"status": "ok"}

        transcribed_text, voice_language = transcribe_audio(audio_bytes)

        if not transcribed_text:
            await send_whatsapp_message(
                sender,
                "Sorry, I could not understand your voice message. "
                "Please speak clearly or type your question."
            )
            return {"status": "ok"}

        logger.info(
            "WhatsApp transcription [%s]: %s",
            voice_language,
            transcribed_text
        )

        try:
            english_query = translate_to_english(
                transcribed_text,
                voice_language
            )

            english_response = handle_query_english(
                session_id=sender,
                english_query=english_query
            )

            response = translate_from_english(
                english_response,
                voice_language
            )

        except RuntimeError as error:
            logger.error("WhatsApp voice translation failed: %s", error)
            response = (
                "The translation service is temporarily unavailable. "
                "Please try again later or send your question in English."
            )

        except Exception as error:
            logger.exception("WhatsApp voice RAG pipeline failed: %s", error)
            response = "Sorry, I encountered an error. Please try again."

        await send_whatsapp_message(to=sender, message=response)
        return {"status": "ok"}

    # --------------------------------------------------
    # WHATSAPP TEXT MESSAGE
    # --------------------------------------------------

    logger.info("WhatsApp text message received from %s", sender)

    try:
        input_result = process_input_query(content)

        english_query = input_result["english_query"]
        reply_language = input_result["reply_language"]

        english_response = handle_query_english(
            session_id=sender,
            english_query=english_query
        )

        response = process_output_response(
            english_response,
            reply_language
        )

    except RuntimeError as error:
        logger.error("WhatsApp text translation failed: %s", error)
        response = (
            "The translation service is temporarily unavailable. "
            "Please try again later or send your question in English."
        )

    except Exception as error:
        logger.exception("WhatsApp text RAG pipeline failed: %s", error)
        response = "Sorry, I encountered an error. Please try again."

    await send_whatsapp_message(to=sender, message=response)

    return {"status": "ok"}


# --------------------------------------------------
# RUN SERVER
# --------------------------------------------------

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
