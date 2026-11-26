import pytest
import asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.database import init_db
from app.services.language_detect import analyze_multilingual_content

@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"

@pytest.mark.asyncio
async def test_language_detection():
    # Pure Hindi
    label, code, stats = analyze_multilingual_content("नमस्ते भारत, आप कैसे हैं?")
    assert "Hindi" in label
    assert code == "hi"

    # Pure English
    label, code, stats = analyze_multilingual_content("Welcome to real-time speech to text transcription.")
    assert "English" in label
    assert code == "en"

    # Multilingual / Hinglish
    label, code, stats = analyze_multilingual_content("Yeh project bohot important hai, we will complete the assignment today.")
    assert "Hinglish" in label or "Multilingual" in label
    assert code == "hi-en"

    # Pure Kannada
    label, code, stats = analyze_multilingual_content("ನಮಸ್ಕಾರ, ನೀವು ಹೇಗಿದ್ದೀರಾ?")
    assert "Kannada" in label
    assert code == "kn"

    # Multilingual / Kanglish (Kannada Script + English)
    label, code, stats = analyze_multilingual_content("ನಮಸ್ಕಾರ, this is a real-time speech test.")
    assert "Kanglish" in label
    assert code == "kn-en"

    # Multilingual / Kanglish (Romanized Kannada + English)
    label, code, stats = analyze_multilingual_content("Namaskara everyone, ee project tumba important ide, please test properly.")
    assert "Kanglish" in label
    assert code == "kn-en"

@pytest.mark.asyncio
async def test_crud_lifecycle():
    await init_db()
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Health check
        res = await client.get("/health")
        assert res.status_code == 200
        assert res.json()["status"] == "healthy"

        # 1. CREATE
        new_item = {
            "title": "Hindi-English Meeting Discussion",
            "content": "Namaste everyone, aaj hum machine learning architecture discuss karenge.",
            "duration": 12.5,
            "engine": "gemini"
        }
        create_res = await client.post("/api/transcriptions", json=new_item)
        assert create_res.status_code == 201
        data = create_res.json()
        item_id = data["id"]
        assert data["title"] == new_item["title"]
        assert data["word_count"] > 0
        assert data["language_code"] == "hi-en"

        # 2. READ (List)
        list_res = await client.get("/api/transcriptions?page=1&limit=10")
        assert list_res.status_code == 200
        list_data = list_res.json()
        assert list_data["total"] >= 1
        assert any(item["id"] == item_id for item in list_data["items"])

        # 3. READ (Single)
        get_res = await client.get(f"/api/transcriptions/{item_id}")
        assert get_res.status_code == 200
        assert get_res.json()["id"] == item_id

        # 4. UPDATE (Edit transcription)
        update_payload = {
            "title": "Updated Meeting Discussion",
            "content": "Namaste team, aaj hum real-time transcription deploy karenge on cloud.",
            "notes": "Reviewed and edited"
        }
        update_res = await client.put(f"/api/transcriptions/{item_id}", json=update_payload)
        assert update_res.status_code == 200
        updated_data = update_res.json()
        assert updated_data["title"] == "Updated Meeting Discussion"
        assert updated_data["status"] == "edited"
        assert updated_data["notes"] == "Reviewed and edited"

        # 5. STATS
        stats_res = await client.get("/api/stats")
        assert stats_res.status_code == 200
        stats_data = stats_res.json()
        assert stats_data["total_transcriptions"] >= 1
        assert stats_data["total_words"] > 0

        # 6. DELETE
        del_res = await client.delete(f"/api/transcriptions/{item_id}")
        assert del_res.status_code == 200

        # Verify deletion
        get_again = await client.get(f"/api/transcriptions/{item_id}")
        assert get_again.status_code == 404
