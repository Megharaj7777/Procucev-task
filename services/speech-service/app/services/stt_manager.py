from typing import Optional
from app.services.stt_base import BaseSTTService
from app.services.gemini_stt import GeminiSTTService
from app.services.whisper_stt import WhisperSTTService
from app.config import settings

class STTManager:
    @staticmethod
    def get_service(engine: Optional[str] = None, api_key: Optional[str] = None) -> BaseSTTService:
        selected_engine = (engine or settings.DEFAULT_STT_ENGINE or "gemini").lower()
        
        if "whisper" in selected_engine or "groq" in selected_engine:
            return WhisperSTTService(api_key=api_key)
        else:
            return GeminiSTTService(api_key=api_key)
