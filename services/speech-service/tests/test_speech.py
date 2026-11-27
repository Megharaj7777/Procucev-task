import pytest
from app.services.language_detect import analyze_multilingual_content
from app.services.redis_manager import redis_manager
from app.services.centrifugo_manager import centrifugo_manager

@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"

@pytest.mark.asyncio
async def test_speech_language_detection():
    # Hinglish detection (Romanized Hindi + English)
    label, code, stats = analyze_multilingual_content("Yeh project bohot important hai, we will complete the assignment today.")
    assert "Hinglish" in label
    assert code == "hi-en"

    # Hindi Devanagari Script
    label, code, stats = analyze_multilingual_content("नमस्ते, आप कैसे हैं? हम आज काम करेंगे।")
    assert "Hindi" in label
    assert code == "hi"

    # Pure English
    label, code, stats = analyze_multilingual_content("Welcome to real-time speech to text transcription.")
    assert "English" in label
    assert code == "en"

@pytest.mark.asyncio
async def test_audio_job_queue_and_centrifugo():
    # Test Redis Queue
    queue_name = "queue:test_audio"
    await redis_manager.enqueue_job(queue_name, {"session_id": "test_1", "chunk": 1})
    item = await redis_manager.dequeue_job(queue_name)
    assert item is not None
    assert item["session_id"] == "test_1"

    # Test Centrifugo publish
    res = await centrifugo_manager.publish("transcriptions:test_1", {"type": "test"})
    assert isinstance(res, bool)
