import os
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    APP_NAME: str = "Procucev Multilingual STT & Transcription Dashboard"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # Database Settings - SQLite async by default for zero-config; PostgreSQL supported seamlessly
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./transcriptions.db")
    
    # Audio & Uploads
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "./uploads")
    
    # Speech-to-Text Providers
    # Options: "gemini" | "whisper_groq" | "browser_local"
    DEFAULT_STT_ENGINE: str = os.getenv("DEFAULT_STT_ENGINE", "gemini")
    
    # Gemini API Key (multilingual / Hinglish speech recognition)
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    
    # Groq API Key (ultra-fast Whisper open-source hosting)
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "*"
    ]

    class Config:
        env_file = ".env"
        extra = "allow"

settings = Settings()
