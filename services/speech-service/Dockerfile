FROM python:3.11-slim
WORKDIR /app

# Install system dependencies including ffmpeg
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python requirements
COPY services/speech-service/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy microservice code
COPY services/speech-service/app ./app
COPY services/speech-service/main.py ./main.py

ENV PYTHONUNBUFFERED=1 \
    PORT=8001 \
    DATABASE_URL="sqlite+aiosqlite:///./transcriptions.db" \
    REDIS_URL="redis://redis:6379/0" \
    CENTRIFUGO_API_URL="http://centrifugo:8000/api"

EXPOSE 8001

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
