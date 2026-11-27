import logging
from typing import Optional
from app.services.stt_base import BaseSTTService
from app.services.whisper_stt import WhisperSTTService
from app.config import settings

logger = logging.getLogger(__name__)

class STTManager:
    @staticmethod
    def get_service(engine: Optional[str] = None, api_key: Optional[str] = None) -> BaseSTTService:
        """
        Factory method returning Groq Whisper Large-v3 STT Service.
        """
        return WhisperSTTService(api_key=api_key or settings.GROQ_API_KEY)
