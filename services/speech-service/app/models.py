import uuid
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, JSON
from app.database import Base

class Transcription(Base):
    __tablename__ = "transcriptions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    session_id = Column(String(64), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(255), nullable=False, default="Untitled Transcription")
    content = Column(Text, nullable=False, default="")
    language = Column(String(64), nullable=False, default="Hinglish (Hindi-English)")
    language_code = Column(String(16), nullable=False, default="hi-en")
    duration = Column(Float, nullable=False, default=0.0) # in seconds
    word_count = Column(Integer, nullable=False, default=0)
    audio_path = Column(String(512), nullable=True) # local file path or URL
    engine = Column(String(64), nullable=False, default="whisper_groq")
    status = Column(String(32), nullable=False, default="completed") # processing, completed, edited, failed
    notes = Column(Text, nullable=True) # User-added tags or notes
    segment_data = Column(JSON, nullable=True) # Optional timestamps & words breakdown
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "session_id": self.session_id,
            "title": self.title,
            "content": self.content,
            "language": self.language,
            "language_code": self.language_code,
            "duration": round(self.duration, 2),
            "word_count": self.word_count,
            "audio_path": self.audio_path,
            "engine": self.engine,
            "status": self.status,
            "notes": self.notes,
            "segment_data": self.segment_data,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
