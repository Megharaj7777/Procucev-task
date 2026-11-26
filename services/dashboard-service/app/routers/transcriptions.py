import os
import re
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, asc, or_
from typing import Optional, List
from datetime import datetime

from app.database import get_db
from app.models import Transcription
from app.schemas import (
    TranscriptionCreate,
    TranscriptionUpdate,
    TranscriptionResponse,
    TranscriptionListResponse
)
from app.services.language_detect import analyze_multilingual_content
from app.services.redis_manager import redis_manager
from app.services.centrifugo_manager import centrifugo_manager

router = APIRouter(prefix="/api/transcriptions", tags=["transcriptions"])

@router.get("", response_model=TranscriptionListResponse)
async def list_transcriptions(
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search in title or content"),
    language: Optional[str] = Query(None, description="Filter by language"),
    sort_by: str = Query("created_at", pattern="^(created_at|duration|word_count|title)$"),
    order: str = Query("desc", pattern="^(asc|desc)$")
):
    """
    List all transcriptions with search, filter, pagination, and sorting.
    Cached in Redis with TTL 30 seconds.
    """
    cache_key = f"cache:transcriptions:list:{page}:{limit}:{search or ''}:{language or ''}:{sort_by}:{order}"
    cached = await redis_manager.get_cache(cache_key)
    if cached:
        return TranscriptionListResponse(**cached)

    query = select(Transcription)

    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.where(
            or_(
                Transcription.title.ilike(term),
                Transcription.content.ilike(term),
                Transcription.notes.ilike(term)
            )
        )

    if language and language.strip() and language != "all":
        query = query.where(Transcription.language_code == language.strip())

    # Count total matching rows
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Order
    sort_column = getattr(Transcription, sort_by)
    if order == "desc":
        query = query.order_by(desc(sort_column))
    else:
        query = query.order_by(asc(sort_column))

    # Pagination
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit)

    result = await db.execute(query)
    items = result.scalars().all()

    total_pages = (total + limit - 1) // limit if total > 0 else 1

    resp_obj = TranscriptionListResponse(
        items=items,
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages
    )

    # Save to Redis Cache (TTL: 30s)
    await redis_manager.set_cache(cache_key, resp_obj.model_dump(mode='json'), ttl=30)

    return resp_obj

@router.get("/{transcription_id}", response_model=TranscriptionResponse)
async def get_transcription(
    transcription_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Read a single transcription by ID.
    """
    query = select(Transcription).where(Transcription.id == transcription_id)
    result = await db.execute(query)
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transcription with id {transcription_id} not found"
        )
    return item

@router.post("", response_model=TranscriptionResponse, status_code=status.HTTP_201_CREATED)
async def create_transcription(
    payload: TranscriptionCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Create / Save a new transcription record into the relational database.
    """
    content = payload.content.strip() if payload.content else ""
    words = len(re.findall(r'\b\w+\b', content)) if content else 0
    
    # Auto detect language and code accurately
    lang_label = payload.language
    lang_code = payload.language_code

    if not lang_label or "multilingual" in lang_label.lower():
        detected_label, detected_code, _ = analyze_multilingual_content(content)
        lang_label = detected_label
        lang_code = detected_code
    elif not lang_code:
        label_lower = lang_label.lower()
        if "kanglish" in label_lower:
            lang_code = "kn-en"
        elif "kannada" in label_lower:
            lang_code = "kn"
        elif "hinglish" in label_lower:
            lang_code = "hi-en"
        elif "hindi" in label_lower:
            lang_code = "hi"
        elif "english" in label_lower:
            lang_code = "en"
        else:
            _, lang_code, _ = analyze_multilingual_content(content)

    # Generate a sensible default title if none provided
    title = payload.title
    if not title or title.strip() == "Untitled Transcription":
        first_words = " ".join(content.split()[:6])
        title = first_words if first_words else f"Audio Session - {datetime.utcnow().strftime('%b %d, %H:%M')}"

    new_record = Transcription(
        session_id=payload.session_id or None,
        title=title,
        content=content,
        language=lang_label,
        language_code=lang_code,
        duration=payload.duration or 0.0,
        word_count=payload.word_count or words,
        audio_path=payload.audio_path,
        engine=payload.engine or "gemini",
        status=payload.status or "completed",
        notes=payload.notes,
        segment_data=payload.segment_data
    )

    db.add(new_record)
    await db.commit()
    await db.refresh(new_record)

    # Invalidate Redis Caches and Publish Real-time Event via Centrifugo
    await redis_manager.invalidate_pattern("cache:*")
    await centrifugo_manager.publish("dashboard:events", {
        "event": "created",
        "record": new_record.to_dict()
    })

    return new_record

@router.put("/{transcription_id}", response_model=TranscriptionResponse)
async def update_transcription(
    transcription_id: int,
    payload: TranscriptionUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    Update an existing transcription (CRUD - Update).
    Recalculates word count and updates language detection if content changed.
    """
    query = select(Transcription).where(Transcription.id == transcription_id)
    result = await db.execute(query)
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transcription with id {transcription_id} not found"
        )

    if payload.title is not None:
        item.title = payload.title
    
    if payload.content is not None:
        item.content = payload.content
        item.word_count = len(re.findall(r'\b\w+\b', payload.content))
        # Recalculate language based on edited text
        detected_label, detected_code, _ = analyze_multilingual_content(payload.content)
        item.language = detected_label
        item.language_code = detected_code
        item.status = "edited"

    if payload.language is not None:
        item.language = payload.language
        label_lower = payload.language.lower()
        if "kanglish" in label_lower:
            item.language_code = "kn-en"
        elif "kannada" in label_lower:
            item.language_code = "kn"
        elif "hinglish" in label_lower:
            item.language_code = "hi-en"
        elif "hindi" in label_lower:
            item.language_code = "hi"
        elif "english" in label_lower:
            item.language_code = "en"
    if payload.language_code is not None:
        item.language_code = payload.language_code
    if payload.notes is not None:
        item.notes = payload.notes
    if payload.status is not None:
        item.status = payload.status

    item.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(item)

    # Invalidate Redis Caches and Publish Update Event via Centrifugo
    await redis_manager.invalidate_pattern("cache:*")
    await centrifugo_manager.publish("dashboard:events", {
        "event": "updated",
        "record": item.to_dict()
    })

    return item

@router.delete("/{transcription_id}", status_code=status.HTTP_200_OK)
async def delete_transcription(
    transcription_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a transcription from the relational database (CRUD - Delete).
    Also removes corresponding stored audio file if exists.
    """
    query = select(Transcription).where(Transcription.id == transcription_id)
    result = await db.execute(query)
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transcription with id {transcription_id} not found"
        )

    if item.audio_path and os.path.exists(item.audio_path):
        try:
            os.remove(item.audio_path)
        except Exception:
            pass

    await db.delete(item)
    await db.commit()

    # Invalidate Redis Caches and Publish Delete Event via Centrifugo
    await redis_manager.invalidate_pattern("cache:*")
    await centrifugo_manager.publish("dashboard:events", {
        "event": "deleted",
        "id": transcription_id
    })

    return {"message": "Transcription deleted successfully", "id": transcription_id}

@router.get("/{transcription_id}/audio")
async def get_audio_file(
    transcription_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Stream audio file associated with the transcription
    """
    query = select(Transcription).where(Transcription.id == transcription_id)
    result = await db.execute(query)
    item = result.scalar_one_or_none()
    if not item or not item.audio_path or not os.path.exists(item.audio_path):
        raise HTTPException(status_code=404, detail="Audio file not found")

    return FileResponse(
        path=item.audio_path,
        media_type="audio/webm",
        filename=os.path.basename(item.audio_path)
    )
