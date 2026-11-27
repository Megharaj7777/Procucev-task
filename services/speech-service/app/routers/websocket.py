import json
import os
import uuid
import time
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from typing import Optional

from app.database import AsyncSessionLocal
from app.models import Transcription
from app.services.stt_manager import STTManager
from app.services.language_detect import analyze_multilingual_content
from app.services.redis_manager import redis_manager
from app.services.centrifugo_manager import centrifugo_manager
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(tags=["realtime-websocket"])

@router.websocket("/ws/transcribe")
async def websocket_realtime_transcription(
    websocket: WebSocket,
    engine: str = Query("whisper_groq"),
    lang: str = Query("hi-en"),
    api_key: Optional[str] = Query(None)
):
    """
    WebSocket endpoint for real-time multilingual Speech-to-Text streaming.
    Receives binary audio chunks, streams back live partial and final transcriptions.
    """
    await websocket.accept()
    session_id = str(uuid.uuid4())
    logger.info(f"WebSocket client connected. Session: {session_id}, Engine: {engine}")

    audio_chunks = []
    start_time = time.time()
    accumulated_text = ""
    stt_service = STTManager.get_service(engine=engine, api_key=api_key)

    try:
        # Acknowledge connection
        await websocket.send_text(json.dumps({
            "type": "connected",
            "session_id": session_id,
            "engine": stt_service.get_engine_name(),
            "message": "Ready to receive multilingual audio stream"
        }))

        while True:
            message = await websocket.receive()
            
            # Binary audio chunk
            if "bytes" in message and message["bytes"]:
                chunk = message["bytes"]
                audio_chunks.append(chunk)

                # Transcribe incremental chunk if buffer is meaningful (e.g. >= 8KB)
                total_bytes = sum(len(c) for c in audio_chunks)
                if total_bytes > 16384:
                    # Run STT on accumulated audio
                    combined_audio = b"".join(audio_chunks)
                    result = await stt_service.transcribe_audio_chunk(
                        combined_audio,
                        mime_type="audio/webm",
                        language_hint=lang
                    )
                    partial_text = result.get("text", "")
                    if partial_text and not result.get("error"):
                        accumulated_text = partial_text
                        msg_payload = {
                            "type": "partial",
                            "session_id": session_id,
                            "text": partial_text,
                            "language": result.get("language", "Multilingual"),
                            "language_code": result.get("language_code", "hi-en"),
                            "is_final": False
                        }
                        # Send to direct websocket
                        await websocket.send_text(json.dumps(msg_payload))
                        # Publish to Centrifugo channel for real-time pub/sub subscribers
                        await centrifugo_manager.publish(f"transcriptions:{session_id}", msg_payload)
                        # Record event in Redis queue
                        await redis_manager.enqueue_job("queue:audio_events", {
                            "session_id": session_id,
                            "text": partial_text,
                            "timestamp": time.time()
                        })

            # Control message (JSON)
            elif "text" in message and message["text"]:
                try:
                    payload = json.loads(message["text"])
                    action = payload.get("action")

                    if action == "save_transcript":
                        # Direct saving from client (e.g. from Web Speech API or manual transcript)
                        client_text = payload.get("text", "").strip()
                        client_title = payload.get("title", "")
                        client_duration = payload.get("duration", 0.0)
                        client_lang = payload.get("language")

                        if client_text:
                            lang_label, lang_code, _ = analyze_multilingual_content(client_text)
                            if client_lang:
                                lang_label = client_lang

                            words = len(client_text.split())
                            
                            async with AsyncSessionLocal() as db:
                                record = Transcription(
                                    session_id=session_id,
                                    title=client_title or f"Live Multilingual Session ({time.strftime('%H:%M:%S')})",
                                    content=client_text,
                                    language=lang_label,
                                    language_code=lang_code,
                                    duration=client_duration or (time.time() - start_time),
                                    word_count=words,
                                    engine=engine,
                                    status="completed"
                                )
                                db.add(record)
                                await db.commit()
                                await db.refresh(record)

                                saved_payload = {
                                    "type": "saved",
                                    "session_id": session_id,
                                    "id": record.id,
                                    "text": record.content,
                                    "language": record.language,
                                    "language_code": record.language_code,
                                    "duration": record.duration,
                                    "word_count": record.word_count,
                                    "is_final": True
                                }
                                await websocket.send_text(json.dumps(saved_payload))
                                await centrifugo_manager.publish(f"transcriptions:{session_id}", saved_payload)
                                await redis_manager.invalidate_pattern("cache:*")
                                await centrifugo_manager.publish("dashboard:events", {
                                    "event": "created",
                                    "record": record.to_dict()
                                })

                    elif action == "stop":
                        # Finalize recording and transcribe full audio
                        duration = time.time() - start_time
                        combined_audio = b"".join(audio_chunks)
                        
                        audio_file_path = None
                        if combined_audio:
                            filename = f"{session_id}.webm"
                            audio_file_path = os.path.join(settings.UPLOAD_DIR, filename)
                            with open(audio_file_path, "wb") as f:
                                f.write(combined_audio)

                        final_text = accumulated_text
                        detected_lang = "Multilingual (Hindi-English)"
                        detected_code = "hi-en"

                        # If audio exists, run final high-accuracy pass
                        if combined_audio and len(combined_audio) > 500:
                            res = await stt_service.transcribe_audio_chunk(
                                combined_audio,
                                mime_type="audio/webm",
                                language_hint=lang
                            )
                            if res.get("text") and not res.get("error"):
                                final_text = res.get("text")
                                detected_lang = res.get("language", detected_lang)
                                detected_code = res.get("language_code", detected_code)

                        # Check if client sent fallback text
                        if not final_text and payload.get("text"):
                            final_text = payload.get("text").strip()
                            detected_lang, detected_code, _ = analyze_multilingual_content(final_text)

                        words = len(final_text.split()) if final_text else 0

                        # Save to database
                        if final_text:
                            async with AsyncSessionLocal() as db:
                                record = Transcription(
                                    session_id=session_id,
                                    title=payload.get("title") or f"Transcription {time.strftime('%b %d, %H:%M')}",
                                    content=final_text,
                                    language=detected_lang,
                                    language_code=detected_code,
                                    duration=round(duration, 2),
                                    word_count=words,
                                    audio_path=audio_file_path,
                                    engine=stt_service.get_engine_name(),
                                    status="completed"
                                )
                                db.add(record)
                                await db.commit()
                                await db.refresh(record)

                                final_payload = {
                                    "type": "final",
                                    "id": record.id,
                                    "session_id": session_id,
                                    "text": record.content,
                                    "language": record.language,
                                    "language_code": record.language_code,
                                    "duration": record.duration,
                                    "word_count": record.word_count,
                                    "is_final": True
                                }
                                # 1. Send via direct websocket
                                await websocket.send_text(json.dumps(final_payload))
                                # 2. Publish completion to Centrifugo session channel
                                await centrifugo_manager.publish(f"transcriptions:{session_id}", final_payload)
                                # 3. Invalidate Redis Caches and broadcast to dashboard channel
                                await redis_manager.invalidate_pattern("cache:*")
                                await centrifugo_manager.publish("dashboard:events", {
                                    "event": "created",
                                    "record": record.to_dict()
                                })
                        else:
                            await websocket.send_text(json.dumps({
                                "type": "final",
                                "session_id": session_id,
                                "text": "",
                                "is_final": True,
                                "message": "No speech detected"
                            }))

                        break

                except Exception as e:
                    logger.error(f"Error handling websocket text message: {e}")

    except WebSocketDisconnect:
        logger.info(f"WebSocket client disconnected for session: {session_id}")
    except Exception as e:
        logger.error(f"WebSocket exception: {e}", exc_info=True)
        try:
            await websocket.send_text(json.dumps({
                "type": "error",
                "message": str(e)
            }))
        except Exception:
            pass
