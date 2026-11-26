from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class TranscriptionBase(BaseModel):
    title: Optional[str] = "Untitled Transcription"
    content: str
    language: Optional[str] = "Multilingual (Hindi-English)"
    language_code: Optional[str] = "hi-en"
    duration: Optional[float] = 0.0
    word_count: Optional[int] = None
    engine: Optional[str] = "gemini"
    notes: Optional[str] = None
    status: Optional[str] = "completed"
    segment_data: Optional[List[Dict[str, Any]]] = None

class TranscriptionCreate(TranscriptionBase):
    session_id: Optional[str] = None
    audio_path: Optional[str] = None

class TranscriptionUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    language: Optional[str] = None
    language_code: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None

class TranscriptionResponse(TranscriptionBase):
    id: int
    session_id: str
    duration: float
    word_count: int
    audio_path: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class TranscriptionListResponse(BaseModel):
    items: List[TranscriptionResponse]
    total: int
    page: int
    limit: int
    total_pages: int

class StatsResponse(BaseModel):
    total_transcriptions: int
    total_duration_seconds: float
    total_words: int
    language_counts: Dict[str, int]
    engine_counts: Dict[str, int]
    recent_activity_count: int
