import os
import io
import logging
import httpx
from typing import Dict, Any, Optional
from app.services.stt_base import BaseSTTService
from app.services.language_detect import analyze_multilingual_content
from app.config import settings

logger = logging.getLogger(__name__)

class WhisperSTTService(BaseSTTService):
    def __init__(self, api_key: Optional[str] = None):
        self.groq_api_key = api_key or settings.GROQ_API_KEY or os.getenv("GROQ_API_KEY", "")

    def get_engine_name(self) -> str:
        return "Whisper Open-Source Multilingual STT"

    async def transcribe_audio_chunk(
        self,
        audio_data: bytes,
        mime_type: str = "audio/webm",
        language_hint: Optional[str] = "hi-en"
    ) -> Dict[str, Any]:
        """
        Transcribes audio using open-source Whisper large-v3.
        Supports multilingual code-mixing (Hindi, English, Hinglish).
        """
        if not audio_data or len(audio_data) < 100:
            return {"text": "", "language": "Unknown", "language_code": "unknown", "engine": self.get_engine_name()}

        if not self.groq_api_key:
            logger.info("GROQ_API_KEY not set for Whisper service.")
            return {
                "text": "[Open-source Whisper engine: Set GROQ_API_KEY for Whisper Large-v3 or use Gemini Live]",
                "language": "Hindi-English",
                "language_code": "hi-en",
                "engine": self.get_engine_name(),
                "error": "MISSING_GROQ_KEY"
            }

        try:
            # Determine extension
            ext = "webm"
            if "wav" in mime_type:
                ext = "wav"
            elif "ogg" in mime_type or "opus" in mime_type:
                ext = "ogg"
            elif "mp3" in mime_type:
                ext = "mp3"

            filename = f"audio_chunk.{ext}"
            files = {
                "file": (filename, audio_data, mime_type)
            }
            # Providing prompt biasing for Hindi / English code-mixing improves Whisper's Hinglish recognition
            data = {
                "model": "whisper-large-v3",
                "prompt": "Transcribe accurately including Hindi, Kannada, English, Hinglish, and Kanglish sentences like: Ee project tumba important ide, we should deploy it today.",
                "response_format": "json"
            }
            headers = {
                "Authorization": f"Bearer {self.groq_api_key}"
            }

            async with httpx.AsyncClient(timeout=30.0) as client:
                res = await client.post(
                    "https://api.groq.com/openai/v1/audio/transcriptions",
                    files=files,
                    data=data,
                    headers=headers
                )
                if res.status_code == 200:
                    resp_json = res.json()
                    transcribed_text = resp_json.get("text", "").strip()
                    lang_label, lang_code, stats = analyze_multilingual_content(transcribed_text)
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
                        "error": f"API error {res.status_code}"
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
