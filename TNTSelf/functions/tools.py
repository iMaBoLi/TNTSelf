from TNTSelf import client
from aiohttp import ClientSession, ClientTimeout
import aiofiles
import requests
from TNTSelf.functions import httpclient
import random
import time
import os


DEFAULT_TIMEOUT = ClientTimeout(total=90, connect=15, sock_read=60)


async def request(url, post=False, head=False, headers=None, evaluate=None,
                  object=False, re_json=False, re_content=False, *args, **kwargs):
    timeout = kwargs.pop("timeout", DEFAULT_TIMEOUT)
    async with ClientSession(headers=headers, timeout=timeout) as session:
        method = session.head if head else (session.post if post else session.get)
        async with method(url, *args, **kwargs) as response:
            response.raise_for_status()
            if evaluate:
                return await evaluate(response)
            if re_json:
                return await response.json(content_type=None)
            if re_content:
                return await response.read()
            if head:
                return dict(response.headers)
            if object:
                # Return a detached response snapshot; the live aiohttp response
                # is intentionally not exposed after its session is closed.
                return {
                    "status": response.status,
                    "headers": dict(response.headers),
                    "url": str(response.url),
                    "text": await response.text(),
                }
            return await response.text()


async def download_file(link, filename, event=None):
    started = time.time()
    os.makedirs(os.path.dirname(os.path.abspath(filename)), exist_ok=True)
    async with ClientSession(timeout=DEFAULT_TIMEOUT) as session:
        async with session.get(link) as response:
            response.raise_for_status()
            total = int(response.headers.get("Content-Length", 0) or 0)
            downloaded = 0
            async with aiofiles.open(filename, "wb") as output:
                async for chunk in response.content.iter_chunked(512 * 1024):
                    if not chunk:
                        continue
                    await output.write(chunk)
                    downloaded += len(chunk)
                    if event and total:
                        await client.create_progress(
                            event, downloaded, total, started,
                            download=True, filename=os.path.basename(filename)
                        )
    return filename


def get_file_size(url):
    response = httpclient.head(url, allow_redirects=True, timeout=(10, 20))
    response.raise_for_status()
    size = response.headers.get("Content-Length")
    return int(size) if size and size.isdigit() else 0


class FakeEmail:
    """Legacy 10MinuteMail client retained for plugins using this API."""

    BASE_URL = "https://10minutemail.net"

    def __init__(self, session=None):
        self.session = session
        self.request = httpclient.new_session(cookies=True)
        self.Buildsession = None

    def Mail(self):
        self.Buildsession = "".join(
            random.choice("qwertyuiopasdfghjklzxcvbnm0987654321") for _ in range(26)
        )
        response = self.request.get(
            f"{self.BASE_URL}/address.api.php",
            params={"new": 1, "sessionid": self.Buildsession, "_": int(time.time() * 1000)},
            timeout=20,
        )
        response.raise_for_status()
        email = response.json()
        permalink = email.get("permalink") or {}
        address = permalink.get("mail")
        if not address:
            raise RuntimeError("Temporary email provider did not return an address")
        self.session = email.get("session_id") or self.Buildsession
        return {"mail": address, "session": self.session}

    def inbox(self, loop=False):
        session_id = self.session or self.Buildsession
        if not session_id:
            raise RuntimeError("Call Mail() before inbox()")
        response = self.request.get(
            f"{self.BASE_URL}/address.api.php",
            params={"sessionid": session_id, "_": int(time.time() * 1000)},
            timeout=20,
        )
        response.raise_for_status()
        mails = response.json().get("mail_list") or []
        if not mails:
            return None
        item = mails[0]
        mail_id = item.get("mail_id")
        if not mail_id:
            return None
        message_response = self.request.get(
            f"{self.BASE_URL}/mail.api.php",
            params={"mailid": mail_id, "sessionid": session_id},
            timeout=20,
        )
        message_response.raise_for_status()
        box = message_response.json()
        replies = (box.get("header_decode") or {}).get("replylist") or [{}]
        sender = replies[0] if replies else {}
        plain = box.get("plain_link") or []
        return {
            "topic": item.get("subject", ""),
            "name": sender.get("name", ""),
            "from": sender.get("address", ""),
            "to": box.get("to", ""),
            "message": plain[0] if plain else "",
            "datetime": item.get("datetime", ""),
        }
