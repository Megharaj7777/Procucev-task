import os
import re
import io
import logging
import httpx
from typing import Dict, Any, Optional
from app.services.stt_base import BaseSTTService
from app.services.language_detect import analyze_multilingual_content
from app.config import settings

logger = logging.getLogger(__name__)

# Hallmark silence / hallucination phrases Whisper produces on ambient noise
SILENCE_HALLUCINATIONS = [
    "subtitles by the amara.org community",
    "amara.org",
    "subtitles by",
    "thank you for watching",
    "thanks for watching",
    "please subscribe",
    "like and subscribe",
    "translated by",
    "mbc",
    "silence",
]

# Regex to detect unwanted scripts: Tamil (\u0B80-\u0BFF), Telugu (\u0C00-\u0C7F), Malayalam (\u0D00-\u0D7F)
# NOTE: Kannada (\u0C80-\u0CFF) and Devanagari Hindi (\u0900-\u097F) are explicitly PRESERVED and ALLOWED!
UNWANTED_TAMIL_SCRIPTS_REGEX = re.compile(r'[\u0B80-\u0BFF\u0C00-\u0C7F\u0D00-\u0D7F]+')

def clean_whisper_text(text: str) -> str:
    """
    Cleans up Whisper output:
    1. Removes known silence hallucination artifacts.
    2. Strips Tamil, Telugu, or Malayalam characters.
    3. Retains native Kannada, Hindi, and English verbatim text.
    """
    if not text:
        return ""
    
    cleaned = text.strip()
    
    # Check silence hallucinations
    lower = cleaned.lower()
    for phrase in SILENCE_HALLUCINATIONS:
        if phrase in lower:
            cleaned = re.sub(re.escape(phrase), '', cleaned, flags=re.IGNORECASE).strip()

    # Strip Tamil / Telugu / Malayalam characters
    cleaned = UNWANTED_TAMIL_SCRIPTS_REGEX.sub('', cleaned).strip()

    # Normalize excessive spaces and punctuation artifacts
    cleaned = re.sub(r'\s+', ' ', cleaned).strip(' .,-\n\t')
    return cleaned

MIME_TO_EXT = {
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/wave": "wav",
    "audio/mpeg": "mp3",
    "audio/mp3": "mp3",
    "audio/x-m4a": "m4a",
    "audio/m4a": "m4a",
    "audio/mp4": "m4a",
    "audio/ogg": "ogg",
    "audio/opus": "ogg",
    "audio/flac": "flac",
    "audio/x-flac": "flac",
    "audio/webm": "webm",
    "audio/aac": "m4a"
}

class WhisperSTTService(BaseSTTService):
    def __init__(self, api_key: Optional[str] = None):
        raw_key = api_key or settings.GROQ_API_KEY or os.getenv("GROQ_API_KEY", "")
        self.groq_api_key = raw_key.strip() if raw_key else ""

    def get_engine_name(self) -> str:
        return "Groq Whisper Large-v3"

    async def transcribe_audio_chunk(
        self,
        audio_data: bytes,
        mime_type: str = "audio/webm",
        language_hint: Optional[str] = "hi-en",
        filename: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Transcribes audio using Groq-hosted open-source Whisper large-v3.
        Supports Kannada, Hindi, English, and Hinglish.
        Guaranteed zero Tamil or unwanted South Indian script output.
        """
        if not audio_data or len(audio_data) < 100:
            return {"text": "", "language": "Unknown", "language_code": "unknown", "engine": self.get_engine_name()}

        if not self.groq_api_key:
            logger.info("GROQ_API_KEY not set for Whisper service.")
            return {
                "text": "[Open-source Whisper engine: Set GROQ_API_KEY in .env]",
                "language": "Hinglish",
                "language_code": "hi-en",
                "engine": self.get_engine_name(),
                "error": "MISSING_GROQ_KEY"
            }

        try:
            # 1. Determine accurate extension and filename for Groq's multi-part decoder
            ext = None
            if filename and "." in filename:
                ext = filename.rsplit(".", 1)[-1].lower()
            
            if not ext or ext not in ["wav", "mp3", "m4a", "ogg", "flac", "webm", "mp4"]:
                clean_mime = (mime_type or "").split(";")[0].strip().lower()
                ext = MIME_TO_EXT.get(clean_mime, "webm")

            final_filename = f"audio_upload.{ext}"
            content_type = f"audio/{ext}" if ext != "mp3" else "audio/mpeg"

            files = {
                "file": (final_filename, audio_data, content_type)
            }

            data = {
                "model": "whisper-large-v3",
                "response_format": "json",
                "temperature": "0.0"
            }

            # 2. Configure language parameter & prompt biasing strictly by user language choice
            if language_hint == "kn":
                data["language"] = "kn"
                data["prompt"] = "ಕನ್ನಡ ಆಡಿಯೋ ಪ್ರತಿಲೇಖನ: ನಮಸ್ಕಾರ, ನೀವು ಹೇಗಿದ್ದೀರಾ? ಕೇವಲ ಕನ್ನಡ ಲಿಪಿಯಲ್ಲಿ ಮಾತ್ರ ನಿಖರವಾಗಿ ಪ್ರತಿಲೇಖನ ಮಾಡಿ."
            elif language_hint == "hi":
                data["language"] = "hi"
                data["prompt"] = "यह हिंदी ऑडियो है। केवल देवनागरी हिंदी लिपि में सटीक प्रतिलेखन करें।"
            elif language_hint == "en":
                data["language"] = "en"
                data["prompt"] = "Verbatim transcription in English only."
            else:
                # Hinglish (Hindi + English)
                data["prompt"] = (
                    "Verbatim transcript in Hindi (देवनागरी), English, or Hinglish: "
                    "Namaste dosto, hum is application ko test kar rahe hain. "
                    "We are testing real-time speech-to-text. Do not output in Tamil."
                )

            headers = {
                "Authorization": f"Bearer {self.groq_api_key}"
            }

            async with httpx.AsyncClient(timeout=45.0) as client:
                res = await client.post(
                    "https://api.groq.com/openai/v1/audio/transcriptions",
                    files=files,
                    data=data,
                    headers=headers
                )
                if res.status_code == 200:
                    resp_json = res.json()
                    raw_text = resp_json.get("text", "").strip()
                    transcribed_text = clean_whisper_text(raw_text)
                    lang_label, lang_code, stats = analyze_multilingual_content(transcribed_text)
                    
                    # If user explicitly requested Kannada, retain Kannada classification
                    if language_hint == "kn" and transcribed_text:
                        lang_label = "Kannada (ಕನ್ನಡ)"
                        lang_code = "kn"

                    return {
                        "text": transcribed_text,
                        "language": lang_label,
                        "language_code": lang_code,
                        "stats": stats,
                        "engine": self.get_engine_name()
                    }
                else:
                    logger.error(f"Groq Whisper STT API error: {res.status_code} - {res.text}")
                    return {
                        "text": "",
                        "language": "Error",
                        "language_code": "err",
                        "engine": self.get_engine_name(),
                        "error": f"Groq API error {res.status_code}: {res.text}"
                    }
        except Exception as e:
            logger.error(f"Error in Whisper STT service: {e}", exc_info=True)
            return {
                "text": "",
                "language": "Error",
                "language_code": "err",
                "engine": self.get_engine_name(),
                "error": str(e)
            }
