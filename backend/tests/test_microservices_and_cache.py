import pytest
import asyncio
from app.services.redis_manager import redis_manager
from app.services.centrifugo_manager import centrifugo_manager

@pytest.mark.asyncio
async def test_redis_cache_and_queue():
    # 1. Test Caching
    test_key = "cache:test:sample_metric"
    test_data = {"total_words": 150, "language": "Kanglish (Code-Mixed)"}

    await redis_manager.set_cache(test_key, test_data, ttl=60)
    cached = await redis_manager.get_cache(test_key)
    assert cached is not None
    assert cached["total_words"] == 150
    assert cached["language"] == "Kanglish (Code-Mixed)"

    # Invalidation
    await redis_manager.invalidate_pattern("cache:test:*")
    after_invalidation = await redis_manager.get_cache(test_key)
    assert after_invalidation is None

    # 2. Test Event Queuing
    queue_name = "queue:test_audio_jobs"
    job_payload = {
        "session_id": "test_sess_123",
        "action": "transcribe_chunk",
        "language_hint": "kn-en"
    }
    await redis_manager.enqueue_job(queue_name, job_payload)
    dequeued = await redis_manager.dequeue_job(queue_name, timeout=1)
    assert dequeued is not None
    assert dequeued["session_id"] == "test_sess_123"
    assert dequeued["language_hint"] == "kn-en"

@pytest.mark.asyncio
async def test_centrifugo_manager():
    # Should safely return boolean without raising uncaught exceptions
    success = await centrifugo_manager.publish("dashboard:events", {
        "event": "test_ping",
        "data": {"status": "ok"}
    })
    # Since Centrifugo may or may not be running in testing mode, it shouldn't crash
    assert isinstance(success, bool)
