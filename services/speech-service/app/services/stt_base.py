from abc import ABC, abstractmethod
from typing import AsyncGenerator, Dict, Any, Optional

class BaseSTTService(ABC):
    """Abstract interface for Speech-to-Text streaming and batch services"""
    
    @abstractmethod
    async def transcribe_audio_chunk(
        self,
        audio_data: bytes,
        mime_type: str = "audio/webm",
        language_hint: Optional[str] = "hi-en",
        filename: Optional[str] = None
    ) -> Dict[str, Any]:
        """Transcribe an audio chunk or full clip"""
        pass

    @abstractmethod
    def get_engine_name(self) -> str:
        """Name of the engine"""
        pass
