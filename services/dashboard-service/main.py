import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.config import settings
from app.database import init_db
from app.routers import transcriptions, stats, stt, websocket
from app.services.redis_manager import redis_manager
from app.services.centrifugo_manager import centrifugo_manager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize Shared Relational DB
    await init_db()
    # Connect to Redis Cache
    await redis_manager.connect()
    yield
    await redis_manager.close()

app = FastAPI(
    title="Procucev AI — Multilingual STT & Dashboard Management Service",
    version="1.0.0",
    description="Full CRUD Operations, Multilingual Speech-to-Text (Gemini & Whisper Groq), Redis Cache, Analytics Engine & Shared Relational DB",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount CRUD and Analytics routers
app.include_router(transcriptions.router)
app.include_router(stats.router)
# Mount STT HTTP and WebSocket routers (supports single-container Railway/Render deployment)
app.include_router(stt.router)
app.include_router(websocket.router)

@app.get("/health")
async def health_check():
    return {
        "service": "dashboard-service",
        "port": int(os.getenv("PORT", 8002)),
        "status": "healthy",
        "redis_connected": redis_manager.is_connected,
        "centrifugo_url": centrifugo_manager.api_url,
        "default_engine": settings.DEFAULT_STT_ENGINE,
        "groq_configured": bool(settings.GROQ_API_KEY)
    }

# Serve frontend build in production if available
frontend_dist = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist"))
if not os.path.exists(frontend_dist):
    frontend_dist = "/frontend/dist"

if os.path.exists(frontend_dist):
    assets_dir = os.path.join(frontend_dist, "assets")
    if os.path.exists(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    async def serve_react_app(full_path: str):
        # Allow API routes and docs to bypass
        if full_path.startswith("api") or full_path.startswith("docs") or full_path.startswith("openapi.json"):
            return None
        index_file = os.path.join(frontend_dist, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file)
        return {"message": "Welcome to Procucev AI. Visit /docs to view OpenAPI documentation."}

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8002))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
