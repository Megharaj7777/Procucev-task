import os
from pathlib import Path
from dotenv import load_dotenv
from pydantic_settings import BaseSettings
from typing import List

# Auto-discover .env from current dir or parent directories
_current = Path(__file__).resolve().parent
for candidate in [_current, _current.parent, _current.parent.parent, Path.cwd()]:
    if (candidate / ".env").exists():
        load_dotenv(candidate / ".env")
        break
    elif (candidate / ".env.example").exists():
        load_dotenv(candidate / ".env.example")

class Settings(BaseSettings):
    APP_NAME: str = "Procucev Multilingual STT & Transcription Dashboard"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # Database Settings - SQLite async by default for zero-config; PostgreSQL supported seamlessly
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./transcriptions.db")
    
    # Audio & Uploads
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "./uploads")
    
    # Speech-to-Text Providers: "whisper_groq" | "browser_webspeech"
    DEFAULT_STT_ENGINE: str = os.getenv("DEFAULT_STT_ENGINE", "whisper_groq")
    
    # Groq API Key (ultra-fast Whisper open-source hosting for Hindi & English)
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "").strip()
    
    # Inter-service communication: Speech Microservice URL
    SPEECH_SERVICE_URL: str = os.getenv("SPEECH_SERVICE_URL", "").strip()
    
    # Redis & Centrifugo
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    CENTRIFUGO_API_URL: str = os.getenv("CENTRIFUGO_API_URL", "http://localhost:8000/api")
    CENTRIFUGO_API_KEY: str = os.getenv("CENTRIFUGO_API_KEY", "my_centrifugo_api_key_procucev")
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:8001",
        "http://localhost:8002",
        "*"
    ]

    class Config:
        env_file = ".env"
        extra = "allow"

settings = Settings()
