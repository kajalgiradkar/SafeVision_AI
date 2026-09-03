# Production Dockerfile for SafeVision AI Unified FastAPI Backend
FROM python:3.11-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000

WORKDIR /app

# Install system runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    portaudio19-dev \
    libgl1 \
    libglib2.0-0 \
    curl \
    tesseract-ocr \
    tesseract-ocr-eng \
    tesseract-ocr-hin \
    tesseract-ocr-mar \
    && rm -rf /var/lib/apt/lists/*
# Copy dependency specifications
COPY requirements.txt .

# Install lightweight CPU-only PyTorch first (reduces image from 4GB to 800MB)
RUN pip install --upgrade pip setuptools wheel && \
    pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY yolov8n.pt .
COPY backend/ ./backend/
COPY ["AI Accessibility + Safe Path Recomendation/", "./AI Accessibility + Safe Path Recomendation/"]
COPY AI_Scene_Understanding/ ./AI_Scene_Understanding/
COPY camera/ ./camera/
COPY emergency/ ./emergency/
COPY multilingual/ ./multilingual/
COPY speech/ ./speech/
COPY voice/ ./voice/
COPY .env.example .env

# Expose standard service port
EXPOSE 8000

# Health check probe
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:${PORT:-8000}/health || exit 1

# Start production ASGI server with uvicorn workers
CMD ["sh", "-c", "uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --proxy-headers --forwarded-allow-ips '*'"]
