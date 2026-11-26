# Stage 1: Build Frontend
FROM node:22-alpine AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build

# Stage 2: Runtime Dashboard Microservice with Static Serving
FROM python:3.11-slim AS runner
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY services/dashboard-service/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY services/dashboard-service/app ./app
COPY services/dashboard-service/main.py ./main.py

# Copy built frontend assets
COPY --from=frontend-builder /app/frontend/dist /frontend/dist

ENV PYTHONUNBUFFERED=1 \
    PORT=8002 \
    DATABASE_URL="sqlite+aiosqlite:///./transcriptions.db" \
    REDIS_URL="redis://redis:6379/0" \
    CENTRIFUGO_API_URL="http://centrifugo:8000/api"

EXPOSE 8002

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8002"]
