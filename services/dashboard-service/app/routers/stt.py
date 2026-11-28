import os
import time
import base64
import logging
from typing import Optional, Dict, Any
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Query, status
from pydantic import BaseModel

from app.database import AsyncSessionLocal
from app.models import Transcription
from app.services.stt_manager import STTManager
from app.services.language_detect import analyze_multilingual_content
from app.services.redis_manager import redis_manager
from app.services.centrifugo_manager import centrifugo_manager
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["speech-recognition"])

class Base64TranscribeRequest(BaseModel):
    audio_base64: str
    mime_type: Optional[str] = "audio/webm"
    engine: Optional[str] = "whisper_groq"
    lang: Optional[str] = "hi-en"
    title: Optional[str] = None
    save_to_db: Optional[bool] = True

@router.get("/stt/engines")
async def get_stt_engines():
    """
    Lists supported Speech-to-Text engines (Groq Whisper Large-v3 and Browser WebSpeech).
    """
    has_groq = bool(settings.GROQ_API_KEY and len(settings.GROQ_API_KEY.strip()) > 10)

    return {
        "engines": [
            {
                "id": "whisper_groq",
                "name": "Whisper Open-Source Large-v3 (Groq)",
                "provider": "Groq High-Speed Inference Engine",
                "model": "whisper-large-v3",
                "configured": has_groq,
                "status": "ready" if has_groq else "missing_key",
                "description": "Ultra-fast open-source Whisper transcription strictly for Hindi, English, and Hinglish code-mixing"
            },
            {
                "id": "browser_webspeech",
                "name": "Browser Native Web Speech API",
                "provider": "Client Chrome / Edge Engine",
                "model": "hi-IN / en-IN / en-US",
                "configured": True,
                "status": "ready",
                "description": "Zero-latency on-device browser speech recognition for Hindi, English, and Hinglish"
            }
        ],
        "default_engine": "whisper_groq"
    }

@router.get("/speech-status")
async def check_speech_service_status():
    """
    Checks connectivity with the isolated speech microservice.
    """
    if not settings.SPEECH_SERVICE_URL:
        return {
            "status": "standalone",
            "url": None,
            "message": "SPEECH_SERVICE_URL not configured. Running in standalone mode."
        }
    
    try:
        import httpx
        target_url = f"{settings.SPEECH_SERVICE_URL.rstrip('/')}/health"
        async with httpx.AsyncClient(timeout=3.0) as client:
            res = await client.get(target_url)
            if res.status_code == 200:
                data = res.json()
                return {
                    "status": "online",
                    "url": settings.SPEECH_SERVICE_URL,
                    "service": data.get("service", "speech-service"),
                    "details": data
                }
            else:
                return {
                    "status": "offline",
                    "url": settings.SPEECH_SERVICE_URL,
                    "error": f"HTTP {res.status_code}"
                }
    except Exception as e:
        return {
            "status": "offline",
            "url": settings.SPEECH_SERVICE_URL,
            "error": str(e)
        }

@router.post("/stt/test-groq")
async def test_groq_connection():
    """
    Test Groq Whisper API connectivity. Proxies through speech-service if configured.
    """
    # If SPEECH_SERVICE_URL is set, proxy through the speech microservice to verify inter-service comms
    if settings.SPEECH_SERVICE_URL:
        try:
            import httpx
            target = f"{settings.SPEECH_SERVICE_URL.rstrip('/')}/api/stt/test-groq"
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(target)
                if res.status_code == 200:
                    data = res.json()
                    data["proxied_via"] = "speech-service (Microservice attached)"
                    return data
                else:
                    raise HTTPException(
                        status_code=res.status_code,
                        detail=f"Speech microservice returned {res.status_code}: {res.text}"
                    )
        except httpx.RequestError as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Speech microservice ({settings.SPEECH_SERVICE_URL}) is OFFLINE or STOPPED! Dashboard remains active."
            )

    if not settings.GROQ_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="GROQ_API_KEY is not configured in the environment."
        )
    try:
        import httpx
        clean_key = (settings.GROQ_API_KEY or "").strip()
        async with httpx.AsyncClient(timeout=10.0) as client:
            headers = {"Authorization": f"Bearer {clean_key}"}
            res = await client.get("https://api.groq.com/openai/v1/models", headers=headers)
            if res.status_code == 200:
                return {
                    "status": "online",
                    "provider": "groq",
                    "model": "whisper-large-v3",
                    "message": "Groq Whisper Large-v3 inference endpoint is operational and authenticated."
                }
            else:
                raise HTTPException(
                    status_code=res.status_code,
                    detail=f"Groq API returned error {res.status_code}: {res.text}"
                )
    except Exception as e:
        logger.error(f"Groq connection test failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Groq connection test failed: {str(e)}"
        )

@router.post("/transcribe")
async def transcribe_audio_file(
    file: Optional[UploadFile] = File(None),
    engine: str = Form("whisper_groq"),
    lang: str = Form("hi-en"),
    title: Optional[str] = Form(None),
    save_to_db: bool = Form(True)
):
    """
    HTTP REST endpoint to transcribe an uploaded audio file (mp3, wav, webm, ogg, m4a).
    Processes audio with Groq Whisper, determines Hindi/English/Hinglish composition, and saves to database.
    """
    if not file:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No audio file provided.")

    audio_bytes = await file.read()
    if len(audio_bytes) < 100:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Audio file is empty or corrupted.")

    mime_type = file.content_type or "audio/webm"
    return await _process_and_save_transcription(
        audio_bytes=audio_bytes,
        mime_type=mime_type,
        engine=engine,
        lang=lang,
        title=title or file.filename or "Audio Upload",
        save_to_db=save_to_db,
        filename=file.filename
    )

@router.post("/transcribe/base64")
async def transcribe_base64_audio(payload: Base64TranscribeRequest):
    """
    HTTP REST endpoint to transcribe base64-encoded audio.
    """
    try:
        audio_bytes = base64.b64decode(payload.audio_base64)
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid base64 audio string.")

    if len(audio_bytes) < 100:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Audio payload is empty.")

    return await _process_and_save_transcription(
        audio_bytes=audio_bytes,
        mime_type=payload.mime_type or "audio/webm",
        engine=payload.engine or "whisper_groq",
        lang=payload.lang or "hi-en",
        title=payload.title or "Base64 Audio Stream",
        save_to_db=payload.save_to_db if payload.save_to_db is not None else True
    )

async def _process_and_save_transcription(
    audio_bytes: bytes,
    mime_type: str,
    engine: str,
    lang: str,
    title: str,
    save_to_db: bool,
    filename: Optional[str] = None
) -> Dict[str, Any]:
    start_time = time.time()
    
    # Check if speech microservice is attached
    if settings.SPEECH_SERVICE_URL:
        try:
            import httpx
            target_url = f"{settings.SPEECH_SERVICE_URL.rstrip('/')}/api/transcribe"
            clean_filename = filename or "audio_upload.webm"
            
            async with httpx.AsyncClient(timeout=60.0) as client:
                files = {"file": (clean_filename, audio_bytes, mime_type)}
                form_data = {
                    "engine": engine,
                    "lang": lang,
                    "title": title,
                    "save_to_db": "false"  # speech-service transcribes, dashboard-service saves to DB
                }
                res = await client.post(target_url, files=files, data=form_data)
                if res.status_code == 200:
                    result = res.json()
                else:
                    raise HTTPException(
                        status_code=res.status_code,
                        detail=f"Speech microservice returned error {res.status_code}: {res.text}"
                    )
        except httpx.RequestError as e:
            logger.error(f"Cannot reach speech-service at {settings.SPEECH_SERVICE_URL}: {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Speech microservice ({settings.SPEECH_SERVICE_URL}) is currently STOPPED or OFFLINE! Audio transcription is unavailable, but Dashboard CRUD and saved records remain active."
            )
    else:
        # Fallback to local STT manager if standalone
        stt_service = STTManager.get_service(engine=engine)
        result = await stt_service.transcribe_audio_chunk(
            audio_data=audio_bytes,
            mime_type=mime_type,
            language_hint=lang,
            filename=filename
        )
    
    elapsed = max(0.5, round(time.time() - start_time, 2))
    transcribed_text = (result.get("text") or "").strip()
    detected_lang_label = result.get("language", "Hinglish (Hindi + English)")
    detected_lang_code = result.get("language_code", lang)
    token_stats = result.get("stats", {})

    record_id = None
    if save_to_db and transcribed_text:
        async with AsyncSessionLocal() as session:
            try:
                new_record = Transcription(
                    title=title,
                    content=transcribed_text,
                    language=detected_lang_label,
                    language_code=detected_lang_code,
                    duration=elapsed,
                    word_count=len(transcribed_text.split()),
                    engine=result.get("engine", "whisper_groq")
                )
                session.add(new_record)
                await session.commit()
                await session.refresh(new_record)
                record_id = new_record.id

                # Real-time Pub/Sub broadcast via Centrifugo
                mutation_payload = {
                    "event": "transcription_created",
                    "data": {
                        "id": new_record.id,
                        "title": new_record.title,
                        "content": new_record.content,
                        "text": new_record.content,
                        "language": new_record.language,
                        "language_code": new_record.language_code,
                        "engine": new_record.engine,
                        "duration": new_record.duration
                    }
                }
                await centrifugo_manager.publish("dashboard:events", mutation_payload)
                # Invalidate stats cache in Redis
                await redis_manager.invalidate_pattern("cache:*")
            except Exception as e:
                logger.error(f"Error persisting transcription record: {e}", exc_info=True)

    return {
        "id": record_id,
        "title": title,
        "text": transcribed_text,
        "language": detected_lang_label,
        "language_code": detected_lang_code,
        "engine": result.get("engine", "whisper_groq"),
        "duration": elapsed,
        "stats": token_stats,
        "error": result.get("error")
    }
