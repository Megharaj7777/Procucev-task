# Stage 1: Build Frontend
FROM node:22-alpine AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build

# Stage 2: Runtime Backend & Static Serving
FROM python:3.11-slim AS runner
WORKDIR /app

# Install system dependencies including ffmpeg for audio processing
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python requirements
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend application
COPY backend/app ./app
COPY backend/pytest.ini ./

# Copy built frontend assets from stage 1
COPY --from=frontend-builder /app/frontend/dist /frontend/dist

# Environment configurations
ENV PYTHONUNBUFFERED=1 \
    PORT=8000 \
    DATABASE_URL="sqlite+aiosqlite:///./transcriptions.db" \
    UPLOAD_DIR="./uploads"

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
