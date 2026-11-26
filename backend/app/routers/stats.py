from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta
from app.database import get_db
from app.models import Transcription
from app.schemas import StatsResponse

router = APIRouter(prefix="/api/stats", tags=["stats"])

@router.get("", response_model=StatsResponse)
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)):
    """
    Returns aggregated metrics for the dashboard overview.
    """
    # Total counts and sums
    total_query = select(
        func.count(Transcription.id),
        func.coalesce(func.sum(Transcription.duration), 0.0),
        func.coalesce(func.sum(Transcription.word_count), 0)
    )
    total_res = await db.execute(total_query)
    total_count, total_duration, total_words = total_res.one()

    # Language distribution
    lang_query = select(
        Transcription.language,
        func.count(Transcription.id)
    ).group_by(Transcription.language)
    lang_res = await db.execute(lang_query)
    lang_counts = {row[0]: row[1] for row in lang_res.all()}

    # Engine distribution
    engine_query = select(
        Transcription.engine,
        func.count(Transcription.id)
    ).group_by(Transcription.engine)
    engine_res = await db.execute(engine_query)
    engine_counts = {row[0]: row[1] for row in engine_res.all()}

    # Recent activity (past 7 days)
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    recent_query = select(func.count(Transcription.id)).where(Transcription.created_at >= seven_days_ago)
    recent_res = await db.execute(recent_query)
    recent_count = recent_res.scalar_one()

    return StatsResponse(
        total_transcriptions=total_count,
        total_duration_seconds=round(total_duration, 2),
        total_words=total_words,
        language_counts=lang_counts,
        engine_counts=engine_counts,
        recent_activity_count=recent_count
    )
