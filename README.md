# Procucev AI • Real-time Multilingual Speech-to-Text & Transcription Dashboard

A full-stack web application for **real-time multilingual speech-to-text transcription** (specifically tailored for Indian code-mixed speech like **Hindi + English / Hinglish**), backed by a relational database with an interactive CRUD dashboard.

Built for the **Procucev AI Tech Hiring Assignment**.

---

## 🌟 Key Features

1. **Real-time Multilingual Speech-to-Text (Hinglish / Kanglish / Hindi / Kannada / English)**:
   - Streams audio chunks in real-time with live waveform visualization and sub-second feedback.
   - Accurately captures code-mixing sentences:
     - **Hinglish**: *"Good morning team, aaj hum machine learning architecture discuss karenge."*
     - **Kanglish**: *"Namaskara everyone, ee project tumba important ide, let's complete this deployment today."*
     - **Kannada Script + English**: *"ನಮಸ್ಕಾರ, ನಿಮ್ಮ ಅಪ್ಲಿಕೇಶನ್ ತುಂಬಾ ಚೆನ್ನಾಗಿದೆ. Real-time transcription is fast."*
   - Dynamic language composition analysis: classifies tokens into Devanagari Hindi, Kannada script, Latin English, Hinglish, and Kanglish.

2. **Pluggable Speech-to-Text Architecture**:
   - **Google Gemini Live / Multimodal Audio API**: High-accuracy Indian multilingual & Hinglish understanding.
   - **Open-Source Whisper Large-v3 (via Groq/Local)**: Hosted open-source model with ultra-fast latency.
   - **Browser Web Speech API Fallback**: Instant client-side speech recognition with zero API key configuration needed.

3. **Relational Database & Full CRUD Dashboard**:
   - **Create**: Live microphone stream recording sessions or manual entry modal.
   - **Read**: Search by keyword, filter by language tag (Hinglish/Hindi/English), multi-column sorting (Date, Duration, Word count), and pagination.
   - **Update**: In-place modal editing of transcription content, title, tags, and notes with automatic word count recalculation.
   - **Delete**: Record deletion with confirmation and automated audio cleanup.
   - **Export**: One-click export of transcripts to JSON, CSV, or TXT.

4. **Production Architecture**:
   - **Backend**: FastAPI (Python), Async SQLAlchemy 2.0, WebSockets, Pydantic v2.
   - **Database**: PostgreSQL (Docker / Cloud) with seamless fallback to SQLite (`aiosqlite`) for zero-setup local development.
   - **Frontend**: React 19, TypeScript, Vite, Tailwind CSS v4, Lucide Icons, Web Audio API Analyser.
   - **Deployment**: Single-container multi-stage Docker build and Docker Compose with PostgreSQL.

---

## 🏗️ Architecture

```mermaid
flowchart TD
    subgraph Client["Frontend (React 19 + TypeScript + Tailwind CSS)"]
        Mic["Microphone Input (MediaRecorder / Web Audio)"]
        Visualizer["Real-time Waveform Canvas"]
        LiveBox["Streaming Transcript Preview"]
        Dashboard["CRUD History Dashboard & Search"]
    end

    subgraph Server["FastAPI Backend (Python 3)"]
        WS["WebSocket Endpoint (/ws/transcribe)"]
        REST["REST API Endpoints (/api/transcriptions, /api/stats)"]
        LangDetector["Multilingual & Hinglish Token Classifier"]
        
        subgraph Engines["STT Engine Layer"]
            Gemini["Gemini Live Multimodal STT"]
            Whisper["Whisper Large-v3 Open-Source"]
            WebSpeech["Browser Native Engine"]
        end
    end

    subgraph Storage["Relational Database"]
        DB[(PostgreSQL / SQLite)]
        Uploads[Local Audio Storage]
    end

    Mic -->|Audio Chunks| WS
    Mic -->|Audio Level| Visualizer
    WS --> Engines
    Engines --> LangDetector
    LangDetector --> WS
    WS -->|Partial & Final Transcripts| LiveBox
    LiveBox -->|Save Action| REST
    Dashboard -->|GET / PUT / DELETE| REST
    REST --> DB
    WS --> Uploads
    REST --> DB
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

## 🐳 Docker & Docker Compose (PostgreSQL)

Run the full stack with **PostgreSQL** database in a single command:

```bash
# Start PostgreSQL and App container
docker compose up --build
```

- Web App: `http://localhost:8000`
- PostgreSQL: `localhost:5432` (User: `postgres`, Password: `postgrespassword`)
- API Docs (Swagger): `http://localhost:8000/docs`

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
