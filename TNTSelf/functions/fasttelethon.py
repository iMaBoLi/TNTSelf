import asyncio
import hashlib
import mimetypes
import os
from typing import BinaryIO, Optional, Union
from telethon import TelegramClient, utils
from telethon.tl.functions.upload import SaveBigFilePartRequest, SaveFilePartRequest
from telethon.tl.functions.upload import GetFileRequest
from telethon.tl.types import (
    Document, InputDocumentFileLocation, InputPeerPhotoFileLocation,
    InputFileLocation, InputPhotoFileLocation, InputEncryptedFile,
    InputStickerSetThumb, InputSecureFileLocation, InputWallPaper,
    InputWallpaperSlug, InputTakeoutFileLocation
)

TypeLocation = Union[
    Document, InputDocumentFileLocation, InputPeerPhotoFileLocation,
    InputFileLocation, InputPhotoFileLocation, InputEncryptedFile,
    InputStickerSetThumb, InputSecureFileLocation, InputWallPaper,
    InputWallpaperSlug, InputTakeoutFileLocation
]

class fast_updown:
    def __init__(self, client: TelegramClient):
        self.client = client

    async def download(
        self, file: TypeLocation, out: Optional[BinaryIO] = None, progress_callback=None
    ) -> str:
        file_size = getattr(file, 'size', 0)
        if file_size == 0:
            raise ValueError("File size is unknown or unsupported!")

        filename = "downloaded_file"
        if isinstance(file, Document) and file.attributes:
            for attr in file.attributes:
                if hasattr(attr, 'file_name'):
                    filename = attr.file_name
                    break

        extension = mimetypes.guess_extension(file.mime_type) if hasattr(file, 'mime_type') else ""
        if not filename.endswith(extension) and extension:
            filename += extension

        out = out or open(filename, "wb")

        part_size = 512 * 1024
        offset = 0

        while offset < file_size:
            chunk = await self.client(GetFileRequest(file, offset, part_size))
            out.write(chunk.bytes)
            offset += len(chunk.bytes)
            if progress_callback:
                await progress_callback(offset, file_size)

        out.close()
        return filename

    async def upload(self, file: BinaryIO, filename: Optional[str] = None, progress_callback=None):
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)

        if file_size == 0:
            raise ValueError("File is empty!")

        filename = filename or os.path.basename(file.name)
        if not filename:
            raise ValueError("Filename could not be determined!")

        mime_type, _ = mimetypes.guess_type(filename)
        extension = mimetypes.guess_extension(mime_type) if mime_type else ""
        if extension and not filename.endswith(extension):
            filename += extension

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