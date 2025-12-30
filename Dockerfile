# AQQuant Industry API - Dockerfile (MVP)
FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# System deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
 && rm -rf /var/lib/apt/lists/*

# Python deps
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# App code
COPY aqquant /app/aqquant

EXPOSE 8000

# Optional Tushare token can be passed via env
# ENV TUSHARE_TOKEN=""

CMD ["uvicorn", "aqquant.industry.api:app", "--host", "0.0.0.0", "--port", "8000"]

