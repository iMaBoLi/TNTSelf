FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    CHROME_BIN=/usr/bin/chromium \
    CHROMEDRIVER=/usr/bin/chromedriver \
    TNTSELF_VERSION=1.21.0 \
    TRANSFER_PART_SIZE_KB=512 \
    MAINPATH=/data/downloads/

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    git build-essential gcc g++ pkg-config libffi-dev libssl-dev \
    ffmpeg libgl1 libglib2.0-0 libsm6 libxext6 libxrender1 \
    chromium chromium-driver \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN uv pip install --system --no-cache -r requirements.txt \
    && uv pip install --system --no-cache --no-deps mega.py \
    && python -c "from Crypto.PublicKey import RSA; from mega import Mega"

COPY . .

RUN python -m compileall -q TNTSelf
RUN mkdir -p /data/downloads

CMD ["python", "-m", "TNTSelf"]
