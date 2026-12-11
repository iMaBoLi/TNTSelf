# syntax=docker/dockerfile:1.7
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TNTSELF_VERSION=1.13.1 \
    TRANSFER_PART_SIZE_KB=512 \
    MAINPATH=/data/downloads/

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    git build-essential gcc g++ pkg-config libffi-dev libssl-dev \
    ffmpeg libgl1 libglib2.0-0 libsm6 libxext6 libxrender1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN --mount=type=cache,id=tntself-pip-cache,target=/root/.cache/pip \
    python -m pip install -r requirements.txt

COPY . .

RUN python -m compileall -q TNTSelf
RUN mkdir -p /data/downloads

CMD ["python", "-m", "TNTSelf"]
