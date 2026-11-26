# Procucev AI • Real-time Multilingual Speech-to-Text & Transcription Dashboard

A full-stack web application for **real-time multilingual speech-to-text transcription** (specifically tailored for Indian code-mixed speech like **Hindi + English / Hinglish**), backed by a relational database with an interactive CRUD dashboard.

Built for the **Procucev AI Tech Hiring Assignment**.

---

## 🌟 Key Features

1. **Real-time Multilingual Speech-to-Text (Kanglish / Hinglish / Kannada / Hindi / English)**:
   - Streams audio chunks in real-time with live waveform visualization and sub-second feedback.
   - Accurately captures code-mixing sentences:
     - **Kanglish**: *"Namaskara everyone, ee project tumba important ide, let's complete this deployment today."*
     - **Hinglish**: *"Good morning team, aaj hum machine learning architecture discuss karenge."*
     - **Kannada Script**: *"ನಮಸ್ಕಾರ, ನಿಮ್ಮ ಅಪ್ಲಿಕೇಶನ್ ತುಂಬಾ ಚೆನ್ನಾಗಿದೆ. Real-time transcription is fast."*
   - Dynamic script and token composition analysis classifying Indic and Latin speech.

2. **Dual Microservice Architecture (Shared Relational Database)**:
   - **Microservice 1 (`speech-service`, Port 8001)**: Real-time audio streaming, chunk ingestion, Gemini/Whisper STT workers, and Redis event queue processing.
   - **Microservice 2 (`dashboard-service`, Port 8002)**: Full CRUD operations, search, filters, pagination, and analytics.
   - Both services share the same **PostgreSQL 16** relational database (`transcriptions` table).

3. **Centrifugo Real-Time Messaging Gateway**:
   - Centrifugo v5 broker connects frontend and microservices via WebSockets / SSE.
   - Publishes partial interim speech tokens directly to `transcriptions:<session_id>`.
   - Broadcasts database mutation events (`created`, `updated`, `deleted`) to `dashboard:events` for instant multi-tab sync without page reloads.

4. **Distributed Caching & Event Queuing (Redis 7)**:
   - **Caching Layer**: Sub-millisecond cached responses for dashboard metrics (`/api/stats`, TTL 60s) and frequent search queries, with automatic cache invalidation upon record mutations.
   - **Event Queue Layer**: Async audio job ingestion stream and background task queue (`queue:audio_jobs`, `queue:audio_events`).

5. **Production Docker Orchestration**:
   - `docker-compose.yml` orchestrates PostgreSQL 16, Redis 7, Centrifugo v5, `speech-service`, `dashboard-service`, and the Unified Frontend Gateway.

---

## 🏗️ Architecture Diagram

```mermaid
flowchart TD
    subgraph Clients["Frontend Clients (React 19 + TypeScript)"]
        UI["Web UI Dashboard & Audio Visualizer"]
        CentClient["Centrifuge-JS Client (WebSocket / SSE)"]
    end

    subgraph MessagingGateway["Real-Time Gateway (Centrifugo v5, Port 8000)"]
        Centrifugo["Centrifugo Message Broker
        • Client Subscriptions
        • Channel Multiplexing
        • Real-Time Broadcasts"]
    end

    subgraph Service1["Microservice 1: Speech Service (Port 8001)"]
        STT_API["Audio Ingestion Endpoint"]
        STT_Workers["STT Inference Workers:
        • Gemini Live Multimodal
        • Whisper Large-v3
        • Language & Script Classifier (Kanglish/Hinglish)"]
    end

    subgraph Service2["Microservice 2: Dashboard Service (Port 8002)"]
        CRUD_API["CRUD REST Endpoints (/api/transcriptions)"]
        Stats_Engine["Analytics & Metrics Engine"]
    end

    subgraph QueueCache["Queue & Cache Layer (Redis 7)"]
        RedisCache[("Redis Cache:
        • Stats Summary (TTL: 60s)
        • Query Cache")]
        EventQueue[("Redis Event Queue:
        • queue:audio_jobs
        • queue:audio_events")]
    end

    subgraph Database["Persistence Layer"]
        Postgres[("Shared PostgreSQL 16 DB:
        • transcriptions Table
        • Connection Pooling (asyncpg)")]
    end

    %% Audio & Live Stream Dataflow
    UI -->|1. Stream Audio WebM/PCM| STT_API
    STT_API -->|2. Push to Processing Queue| EventQueue
    EventQueue -->|3. Consume & Infer| STT_Workers
    STT_Workers -->|4. Interim Tokens via HTTP API| Centrifugo
    Centrifugo -->|5. Instant Sub-second Push| CentClient

    %% Database & Management Dataflow
    STT_Workers -->|6. Persist Completed Audio| Postgres
    CRUD_API -->|7. Read/Write/Update/Delete| Postgres
    CRUD_API -->|8. Check / Invalidate Cache| RedisCache
    Stats_Engine -->|9. Cached Analytics Query| RedisCache
    CRUD_API -->|10. Broadcast Change Event| Centrifugo
    Centrifugo -->|11. Instant Dashboard Auto-Sync| CentClient
```

---

## 📊 Database Schema (Relational)

Table: `transcriptions`

| Column | Type | Description |
| :--- | :--- | :--- |
| `id` | `INTEGER` | Primary Key, Auto-increment |
| `session_id` | `VARCHAR(64)` | Unique UUID identifier for the recording session |
| `title` | `VARCHAR(255)` | Human-readable title or generated phrase |
| `content` | `TEXT` | Full verbatim transcribed text |
| `language` | `VARCHAR(64)` | Detected language (`Hinglish (Code-Mixed)`, `Hindi`, `English`) |
| `language_code`| `VARCHAR(16)` | Short code (`hi-en`, `hi`, `en`) |
| `duration` | `FLOAT` | Recording duration in seconds |
| `word_count` | `INTEGER` | Total words transcribed |
| `audio_path` | `VARCHAR(512)` | Optional relative path to stored audio file |
| `engine` | `VARCHAR(64)` | Engine used (`gemini`, `whisper_groq`, `browser_webspeech`) |
| `status` | `VARCHAR(32)` | Status (`completed`, `edited`, `processing`) |
| `notes` | `TEXT` | User notes or categorization tags |
| `created_at` | `TIMESTAMP` | Record creation timestamp (UTC) |
| `updated_at` | `TIMESTAMP` | Last updated timestamp (UTC) |

---

## 🚀 Quick Start (Local Development)

### Prerequisites
- Python 3.10+
- Node.js 18+
- Git

### 1. Clone & Configure
```bash
git clone <your-repo-url>
cd Procucev
cp .env.example .env
```

### 2. Backend Setup
```bash
# Create and activate virtual environment
python -m venv venv

# Windows:
.\venv\Scripts\activate
# Linux / macOS:
source venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt

# Run test suite
cd backend
pytest
cd ..
```

### 3. Frontend Setup & Build
```bash
cd frontend
npm install
npm run build
cd ..
```

### 4. Run the Full Application
```bash
# From project root with venv activated:
cd backend
python -m uvicorn app.main:app --reload --port 8000
```
Open **`http://localhost:8000`** in your browser. The single FastAPI server serves both the REST API, WebSockets, and the React frontend!

---

## 🐳 Docker Compose Multi-Service Orchestration

Run the complete microservices ecosystem in a single command:

```bash
docker compose up --build
```

### Services & Ports:
| Service | Role | Internal / External Port |
| :--- | :--- | :--- |
| **`postgres`** | Shared PostgreSQL 16 Database | `5432` |
| **`redis`** | Cache & Event Queuing Engine | `6379` |
| **`centrifugo`** | Real-time WebSocket Messaging Gateway | `8000` |
| **`speech-service`** | Microservice 1: Audio Ingestion & STT Workers | `8001` |
| **`dashboard-service`**| Microservice 2: CRUD, Analytics & Cache Manager | `8002` |
| **`app`** | Unified Full-Stack Gateway & Frontend | `8080` (or `8000` locally) |

---

## ⚡ Running Microservices Locally (Development Mode)

If you prefer running without Docker:
```bash
# 1. Microservice 1: Speech Service (Port 8001)
cd services/speech-service
python main.py

# 2. Microservice 2: Dashboard Service (Port 8002)
cd services/dashboard-service
python main.py

# 3. Or Run the Unified Full-Stack Server (Port 8000)
cd backend
python -m uvicorn app.main:app --port 8000 --reload
```

---

## 🌐 Cloud Deployment Guide

### Deploying on Render / Railway / Fly.io

1. **Render (One-click Web Service)**:
   - Create a **Web Service** pointing to your GitHub repository.
   - Runtime: **Docker** (Uses the included multi-stage `Dockerfile`).
   - Add environment variables:
     - `DATABASE_URL`: Add a Render PostgreSQL internal connection URL or leave blank to use SQLite.
     - `GEMINI_API_KEY`: *(Optional)* Your Gemini API key.
     - `GROQ_API_KEY`: *(Optional)* Your Groq API key for Whisper.
   - Build & Start: Handled automatically via Docker.

2. **Railway**:
   - Click **New Project** -> **Deploy from GitHub repo**.
   - Add a **PostgreSQL** plugin.
   - Reference `DATABASE_URL` in the service settings.

3. **Hugging Face Spaces**:
   - Create a **Docker Space**.
   - Push repository files; HF Spaces will build and expose port 7860/8000.

---

## 📡 API Reference

### REST Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Health check and engine configuration status |
| `GET` | `/api/transcriptions` | List transcriptions with pagination (`?page=1&limit=10&search=keyword&language=hi-en&sort_by=created_at&order=desc`) |
| `GET` | `/api/transcriptions/{id}` | Read single transcription by ID |
| `POST` | `/api/transcriptions` | Create new transcription record (CRUD Create) |
| `PUT` | `/api/transcriptions/{id}` | Update transcription text, title, or notes (CRUD Update) |
| `DELETE` | `/api/transcriptions/{id}` | Delete transcription and audio file (CRUD Delete) |
| `GET` | `/api/stats` | Aggregated dashboard metrics (counts, durations, language breakdown) |

### WebSocket Endpoint

```
ws://localhost:8000/ws/transcribe?engine=gemini&lang=hi-en
```

- **Client -> Server (Binary)**: Raw PCM / WebM Opus audio chunks (streamed every 250ms).
- **Client -> Server (JSON Control)**:
  ```json
  { "action": "stop", "text": "final text fallback", "duration": 12.4 }
  ```
- **Server -> Client (JSON Stream)**:
  ```json
  {
    "type": "partial",
    "text": "Namaste everyone, aaj hum...",
    "language": "Hinglish (Hindi + English)",
    "is_final": false
  }
  ```

---

## 🧪 Automated Tests

The backend test suite covers database initialization, CRUD lifecycles, and multilingual token classification:

```bash
cd backend
pytest -v
```

Output:
```
tests/test_api.py::test_language_detection PASSED
tests/test_api.py::test_crud_lifecycle PASSED
============================== 2 passed in 1.59s ==============================
```

---

## 👨‍💻 Deliverables Checklist

- [x] Web application Speech to Text service with real-time transcription
- [x] Multilingual handling (Hindi + English / Hinglish code-mixing)
- [x] Relational Database integration (PostgreSQL & SQLite)
- [x] Dashboard with full CRUD operations (Create, Read, Update, Delete)
- [x] Gemini Live / Whisper Open-Source pluggable engines + Web Speech fallback
- [x] Dockerfile & docker-compose.yml for production deployment
- [x] Full test suite with pytest
- [x] Ready for GitHub publication & Cloud deployment
