"""Reliable, memory-bounded Telegram media transfers.

This module deliberately delegates MTProto transport/authentication to Telethon's
supported transfer methods instead of maintaining private MTProto senders. It
keeps the project's fast_updown API while using large transfer parts and proper
file/progress cleanup.
"""
import asyncio
import hashlib
import logging
import os
from pathlib import Path
from typing import BinaryIO, Optional, Tuple

from telethon import TelegramClient, helpers, utils
from telethon.helpers import _maybe_await
from telethon.tl.types import TypeInputFile

log = logging.getLogger("TNTSelf.transfer")

# Telegram's supported part sizes are KiB multiples. 512 KiB is a practical
# throughput/memory balance; Telegram/Telethon may clamp it for small files.
DEFAULT_PART_SIZE_KB = max(64, min(512, int(os.getenv("TRANSFER_PART_SIZE_KB", "512"))))


async def TransferTel(
    client: TelegramClient,
    response: BinaryIO,
    filename: str,
    progress_callback=None,
) -> Tuple[TypeInputFile, int]:
    """Compatibility wrapper used by older plugins."""
    file_size = os.fstat(response.fileno()).st_size
    response.seek(0)
    uploaded = await client.upload_file(
        response,
        file_size=file_size,
        file_name=os.path.basename(filename or getattr(response, "name", "file")),
        part_size_kb=DEFAULT_PART_SIZE_KB,
        progress_callback=progress_callback,
    )
    return uploaded, file_size


def _safe_filename(name: Optional[str]) -> str:
    name = os.path.basename(name or "").strip()
    return name or "telegram_media"


class fast_updown:
    """Drop-in fast upload/download helper attached to each user client."""

    def __init__(self, sinclient: TelegramClient):
        self.client = sinclient

    async def download(self, event, outfile=None, progress_callback=None):
        media = getattr(event, "file", None)
        if media is None:
            raise ValueError("The message does not contain downloadable media")

        if outfile is None:
            filename = _safe_filename(getattr(media, "name", None))
            if filename == "telegram_media":
                media_id = getattr(getattr(event, "media", None), "id", None)
                extension = getattr(media, "ext", "") or ""
                filename = f"{media_id or getattr(media, 'id', 'media')}{extension}"
            outfile = os.path.join(self.client.PATH, filename)

        output_path = Path(outfile).expanduser()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        size = int(getattr(media, "size", 0) or 0)
        dc_id, location = utils.get_input_location(event)

        callback = progress_callback
        if callback is None:
            callback = getattr(event, "progress", None)
            if callback:
                callback = callback(download=True, filename=output_path.name)

        try:
            with output_path.open("wb") as stream:
                await self.client.download_file(
                    location,
                    stream,
                    part_size_kb=DEFAULT_PART_SIZE_KB,
                    file_size=size or None,
                    progress_callback=callback,
                )
            return str(output_path)
        except Exception:
            try:
                output_path.unlink(missing_ok=True)
            except OSError:
                log.warning("Could not remove incomplete download: %s", output_path)
            log.exception("Telegram download failed (dc=%s, file=%s)", dc_id, output_path)
            raise

    async def upload(self, file, progress_callback=None):
        path = Path(file).expanduser()
        if not path.is_file():
            raise FileNotFoundError(path)

        try:
            with path.open("rb") as stream:
                uploaded, _ = await TransferTel(
                    self.client, stream, path.name, progress_callback
                )
            return uploaded
        except Exception:
            log.exception("Telegram upload failed: %s", path)
            raise
