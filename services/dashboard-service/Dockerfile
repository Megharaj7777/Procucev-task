FROM python:3.11-slim
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python requirements
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt redis

# Copy shared backend code and service entrypoint
COPY backend/app ./app
COPY services/dashboard-service/main.py ./main.py

ENV PYTHONUNBUFFERED=1 \
    PORT=8002 \
    DATABASE_URL="sqlite+aiosqlite:///./transcriptions.db" \
    REDIS_URL="redis://redis:6379/0" \
    CENTRIFUGO_API_URL="http://centrifugo:8000/api"

EXPOSE 8002

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8002"]
