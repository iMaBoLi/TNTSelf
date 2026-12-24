FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    CHROME_BIN=/usr/bin/chromium \
    CHROMEDRIVER=/usr/bin/chromedriver \
    TRANSFER_PART_SIZE_KB=512 \
    MAINPATH=/data/downloads/

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    git build-essential gcc g++ pkg-config libffi-dev libssl-dev \
    ffmpeg fonts-dejavu-core fonts-liberation fonts-noto-core fonts-noto-cjk fonts-noto-color-emoji fonts-unifont libfribidi0 libgl1 libglib2.0-0 libsm6 libxext6 libxrender1 \
    chromium chromium-driver \
    tesseract-ocr tesseract-ocr-osd tesseract-ocr-eng tesseract-ocr-fas tesseract-ocr-ara \
    tesseract-ocr-deu tesseract-ocr-fra tesseract-ocr-spa tesseract-ocr-rus tesseract-ocr-tur \
    tesseract-ocr-ita tesseract-ocr-jpn tesseract-ocr-kor tesseract-ocr-chi-sim tesseract-ocr-hin \
    tesseract-ocr-por tesseract-ocr-nld \
    && rm -rf /var/lib/apt/lists/*

# Keep everything that changes often below the apt layer, so a redeploy reuses it from the cache.
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/
COPY requirements.txt .
RUN uv pip install --system --no-cache -r requirements.txt \
    && uv pip install --system --no-cache --no-deps mega.py \
    && python -c "from Crypto.PublicKey import RSA; from mega import Mega"

COPY . .
# Untouched copy of the deployed code, added to every backup.
RUN cp -a /app /opt/tntself-source

RUN python -m compileall -q TNTSelf
RUN mkdir -p /data/downloads

CMD ["python", "-m", "TNTSelf"]
