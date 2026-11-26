import pytest
from httpx import AsyncClient, ASGITransport
from main import app
from app.database import init_db
from app.services.redis_manager import redis_manager

@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"

@pytest.mark.asyncio
async def test_dashboard_crud_and_caching():
    await init_db()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Health check
        res = await client.get("/health")
        assert res.status_code == 200
        assert res.json()["service"] == "dashboard-service"

        # 1. CREATE
        new_item = {
            "title": "Kanglish Test Meeting",
            "content": "Namaskara, ee task tumba important ide. Let's finish the test.",
            "duration": 15.0
        }
        create_res = await client.post("/api/transcriptions", json=new_item)
        assert create_res.status_code == 201
        created = create_res.json()
        item_id = created["id"]
        assert created["language_code"] == "kn-en"
        assert "Kanglish" in created["language"]

        # 2. READ (List)
        list_res = await client.get("/api/transcriptions?page=1&limit=10")
        assert list_res.status_code == 200
        assert list_res.json()["total"] >= 1

        # 3. STATS (Cached)
        stats_res = await client.get("/api/stats")
        assert stats_res.status_code == 200
        assert stats_res.json()["total_transcriptions"] >= 1

        # 4. UPDATE
        update_res = await client.put(f"/api/transcriptions/{item_id}", json={
            "title": "Updated Kanglish Meeting",
            "notes": "Verified by test suite"
        })
        assert update_res.status_code == 200
        assert update_res.json()["notes"] == "Verified by test suite"

        # 5. DELETE
        del_res = await client.delete(f"/api/transcriptions/{item_id}")
        assert del_res.status_code == 200

