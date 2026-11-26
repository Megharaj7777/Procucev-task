import os
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Add backend directory to sys.path to leverage shared components
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend")))

from app.config import settings
from app.database import init_db
from app.routers import transcriptions, stats
from app.services.redis_manager import redis_manager
from app.services.centrifugo_manager import centrifugo_manager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize Shared DB tables
    await init_db()
    # Connect to Redis
    await redis_manager.connect()
    yield
    await redis_manager.close()

app = FastAPI(
    title="Microservice 2: Dashboard & CRUD Management Service",
    version="1.0.0",
    description="Full CRUD Operations, Redis Caching, Analytics Engine & Shared Relational Database",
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

@app.get("/health")
async def health():
    return {
        "service": "dashboard-service",
        "port": int(os.getenv("PORT", 8002)),
        "status": "healthy",
        "redis_connected": redis_manager.is_connected,
        "centrifugo_url": centrifugo_manager.api_url
    }

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8002))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
