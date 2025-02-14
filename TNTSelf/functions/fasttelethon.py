import asyncio
import hashlib
import os
import random
from typing import AsyncGenerator, BinaryIO, Optional, Tuple, Union
from telethon import TelegramClient, utils
from telethon.tl.functions.upload import GetFileRequest, SaveBigFilePartRequest, SaveFilePartRequest
from telethon.tl.types import InputFile, InputFileBig, TypeInputFile, Document, InputDocumentFileLocation, InputPeerPhotoFileLocation, InputFileLocation, InputPhotoFileLocation
from telethon.tl.functions.auth import ExportAuthorizationRequest, ImportAuthorizationRequest
from telethon.network import MTProtoSender

TypeLocation = Union[Document, InputDocumentFileLocation, InputPeerPhotoFileLocation, InputFileLocation, InputPhotoFileLocation]

class FastTransferrer:
    def __init__(self, client: TelegramClient, dc_id: Optional[int] = None) -> None:
        self.client = client
        self.loop = client.loop
        self.dc_id = dc_id or client.session.dc_id
        self.auth_key = client.session.auth_key if client.session.dc_id == dc_id else None

    async def _create_sender(self):
        dc = await self.client._get_dc(self.dc_id)
        sender = MTProtoSender(self.auth_key, loggers=self.client._log)
        await sender.connect(
            self.client._connection(
                dc.ip_address,
                dc.port,
                dc.id,
                loggers=self.client._log,
                proxy=self.client._proxy,
            )
        )
        await sender._send_pings()
        if not self.auth_key:
            if self.client.session.dc_id != self.dc_id:
                auth = await self.client(ExportAuthorizationRequest(self.dc_id))
                await sender.send(ImportAuthorizationRequest(id=auth.id, bytes=auth.bytes))
                self.auth_key = sender.auth_key
        await sender.wait_connected()
        return sender

    async def upload(self, file_id: int, file_size: int, data: bytes, is_large: bool, part_size: int, part_count: int):
        sender = await self._create_sender()
        request = SaveBigFilePartRequest(file_id, 0, part_count, data) if is_large else SaveFilePartRequest(file_id, 0, data)
        await self.client._call(sender, request)

    async def download(self, file: TypeLocation, file_size: int, part_size: int) -> AsyncGenerator[bytes, None]:
        sender = await self._create_sender()
        request = GetFileRequest(file, offset=0, limit=part_size)
        for _ in range((file_size + part_size - 1) // part_size):
            result = await self.client._call(sender, request)
            if result.bytes:
                yield result.bytes
            request.offset += part_size

async def stream_file(file: BinaryIO, chunk_size: int = 1024) -> AsyncGenerator[bytes, None]:
    while chunk := file.read(chunk_size):
        yield chunk

async def upload_file(client: TelegramClient, file: BinaryIO, progress_callback: Optional[callable] = None) -> Tuple[TypeInputFile, int]:
    file_id, file_size = random.randint(-9223372036854775808, 9223372036854775807), os.path.getsize(file.name)
    hash_md5, uploader = hashlib.md5(), FastTransferrer(client)
    part_size, part_count, is_large = utils.get_appropriated_part_size(file_size) * 1024, (file_size + 1023) // 1024, file_size > 10 * 1024 * 1024

    async for data in stream_file(file):
        if progress_callback:
            await progress_callback(file.tell(), file_size)
        hash_md5.update(data)
        await uploader.upload(file_id, file_size, data, is_large, part_size, part_count)

    input_file = InputFileBig(file_id, part_count, file.name) if is_large else InputFile(file_id, part_count, file.name, hash_md5.hexdigest())
    return input_file, file_size

class fast_updown:
    def __init__(self, client: TelegramClient):
        self.client = client

    async def download(self, event, outfile: Optional[str] = None, progress_callback: Optional[callable] = None):
        outfile = outfile or os.path.join(self.client.PATH, event.file.name or f"{event.file.id}{event.file.ext}")
        with open(outfile, "wb") as opfile:
            downloader = FastTransferrer(self.client, utils.get_input_location(event)[0])
            async for data in downloader.download(utils.get_input_location(event)[1], event.file.size, 1024):
                opfile.write(data)
                if progress_callback:
                    await progress_callback(opfile.tell(), event.file.size)
        return outfile

    async def upload(self, file_path: str, progress_callback: Optional[callable] = None):
        with open(file_path, "rb") as file:
            return await upload_file(self.client, file, progress_callback)