import os
import base64
import logging
from typing import Dict, Any, Optional
from app.services.stt_base import BaseSTTService
from app.services.language_detect import analyze_multilingual_content
from app.config import settings

logger = logging.getLogger(__name__)

class GeminiSTTService(BaseSTTService):
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY", "")
        self.client = None
        if self.api_key:
            try:
                from google import genai
                self.client = genai.Client(api_key=self.api_key)
            except Exception as e:
                logger.error(f"Failed to initialize Google GenAI Client: {e}")

    def get_engine_name(self) -> str:
        return "Gemini Live Multilingual STT"

    async def transcribe_audio_chunk(
        self,
        audio_data: bytes,
        mime_type: str = "audio/webm",
        language_hint: Optional[str] = "hi-en"
    ) -> Dict[str, Any]:
        """
        Transcribes the provided audio bytes using Gemini multimodal audio capabilities.
        Handles Hindi, English, and code-mixed Hinglish.
        """
        if not audio_data or len(audio_data) < 100:
            return {"text": "", "language": "Unknown", "language_code": "unknown", "engine": self.get_engine_name()}

        if not self.api_key or not self.client:
            logger.warning("Gemini API key is not configured. Providing fallback response.")
            return {
                "text": "[Gemini API key not set. Please set GEMINI_API_KEY in backend/.env]",
                "language": "Hindi-English (Config Missing)",
                "language_code": "hi-en",
                "engine": self.get_engine_name(),
                "error": "MISSING_API_KEY"
            }

        try:
            from google.genai import types
            
            prompt = (
                "You are an expert real-time Speech-to-Text transcriber specialized in Indian multilingual speech "
                "(Hindi, Kannada, English, and code-mixed Hinglish & Kanglish). Transcribe the spoken words in the audio precisely. "
                "Retain English words in English alphabet, and transcribe Hindi / Kannada either in natural phonetic script "
                "or Kannada/Devanagari script matching the speaker's natural flow. Output ONLY the verbatim transcribed words, "
                "nothing else. No intro, no quotes, no explanations."
            )

            # Convert bytes to Part
            part = types.Part.from_bytes(data=audio_data, mime_type=mime_type)

            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[prompt, part],
            )
            
            raw_text = (response.text or "").strip()
            # Clean up potential markdown formatting or quotes
            clean_text = raw_text.strip('"`\' \n')
            
            # Analyze multilingual composition
            lang_label, lang_code, stats = analyze_multilingual_content(clean_text)

            return {
                "text": clean_text,
                "language": lang_label,
                "language_code": lang_code,
                "stats": stats,
                "engine": self.get_engine_name()
            }

        except Exception as e:
            logger.error(f"Error calling Gemini STT: {e}", exc_info=True)
            # Try gemini-2.0-flash if gemini-2.5-flash has quota or preview change
            try:
                from google.genai import types
                part = types.Part.from_bytes(data=audio_data, mime_type=mime_type)
                response = self.client.models.generate_content(
                    model="gemini-2.0-flash",
                    contents=[prompt, part],
                )
                clean_text = (response.text or "").strip().strip('"`\' \n')
                lang_label, lang_code, stats = analyze_multilingual_content(clean_text)
                return {
                    "text": clean_text,
                    "language": lang_label,
                    "language_code": lang_code,
                    "stats": stats,
                    "engine": self.get_engine_name()
                }
            except Exception as e2:
                logger.error(f"Fallback model failed too: {e2}")
                return {
                    "text": "",
                    "language": "Error",
                    "language_code": "err",
                    "engine": self.get_engine_name(),
                    "error": str(e)
                }
