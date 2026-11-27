import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.routers import transcriptions, stats, stt, websocket
from app.services.redis_manager import redis_manager
from app.services.centrifugo_manager import centrifugo_manager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize Shared Relational DB
    await init_db()
    # Connect to Redis
    await redis_manager.connect()
    yield
    await redis_manager.close()

app = FastAPI(
    title="Microservice 1: Speech Ingestion & STT Service",
    version="1.0.0",
    description="Real-time Audio Streaming, Chunk Ingestion, Groq Whisper STT Workers, Audio File Upload Transcribe, and Centrifugo Pub/Sub",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount all routers
app.include_router(transcriptions.router)
app.include_router(stats.router)
app.include_router(stt.router)
app.include_router(websocket.router)

@app.get("/health")
async def health_check():
    return {
        "service": "speech-service",
        "port": int(os.getenv("PORT", 8001)),
        "status": "healthy",
        "redis_connected": redis_manager.is_connected,
        "centrifugo_url": centrifugo_manager.api_url,
        "default_engine": settings.DEFAULT_STT_ENGINE,
        "groq_configured": bool(settings.GROQ_API_KEY)
    }

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8001))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
