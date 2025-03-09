import asyncio
import hashlib
import os
from typing import BinaryIO, Union
from telethon import TelegramClient, utils
from telethon.tl.functions.upload import SaveBigFilePartRequest, SaveFilePartRequest
from telethon.tl.functions.upload import GetFileRequest
from telethon.tl.types import (
    Document, InputDocumentFileLocation, InputPeerPhotoFileLocation,
    InputFileLocation, InputPhotoFileLocation, InputFile, InputFileBig
)

TypeLocation = Union[
    Document, InputDocumentFileLocation, InputPeerPhotoFileLocation,
    InputFileLocation, InputPhotoFileLocation
]

class fast_updown:
    def __init__(self, client: TelegramClient):
        self.client = client

    async def download(self, file: TypeLocation, out: BinaryIO, progress_callback=None):
        file_size = getattr(file, 'size', 0)
        if file_size == 0: return
        part_size = 512 * 1024
        offset = 0

        while offset < file_size:
            chunk = await self.client(GetFileRequest(file, offset, part_size))
            out.write(chunk.bytes)
            offset += len(chunk.bytes)
            if progress_callback:
                await progress_callback(offset, file_size)

    async def upload(self, file: BinaryIO, filename: str, progress_callback=None):
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)
        if file_size == 0: return
        file_id = utils.generate_random_long()
        part_size = 512 * 1024
        is_large = file_size > 10 * 1024 * 1024
        uploaded_bytes = 0
        for part_index, chunk in enumerate(iter(lambda: file.read(part_size), b"")):
            await self.client(
                SaveBigFilePartRequest(file_id, part_index, file_size, chunk)
                if is_large else SaveFilePartRequest(file_id, part_index, chunk)
            )
            uploaded_bytes += len(chunk)
            if progress_callback:
                await progress_callback(uploaded_bytes, file_size)
        return InputFileBig(file_id, file_size, filename) if is_large else InputFile(
            file_id, file_size, filename, hashlib.md5(file.read()).hexdigest()
        )