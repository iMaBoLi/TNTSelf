"""Shared engine of the AI plugins in TNTSelf/plugins/ai.

Every plugin describes one service (or one section of a site) and calls register().
All text services share one conversation history per account, saved in the database,
so a conversation can be continued from any chat and with any other service.
"""
import asyncio
import base64
import os
import re
import shutil
import tempfile
import time
from urllib.parse import quote

import aiohttp
from pyrogram import enums

from TNTSelf import client

SERVICES = {}  # command -> service, used by the AiHelp command
CONTEXT_MESSAGES = 20
CONTEXT_CHARS = 16000
NOT_CHAT = ("embed", "whisper", "tts", "guard", "rerank", "diffusion", "moderation", "ocr", "transcri",
            "speech", "voxtral", "image", "bge", "lyria", "aura", "nvr-", "safety", "reward", "parakeet",
            "orpheus", "solaria", "translate", "detector")
_LOCKS = {}
_TASKS = set()


class AIError(Exception):
    pass


# ---------------------------------------------------------------- helpers

async def http(method, url, token=None, json=None, data=None, params=None, timeout=120, raw=False):
    """One request. Returns parsed JSON, or (bytes, content type) when raw."""
    headers = {"User-Agent": "TNTSelf"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=timeout), headers=headers) as session:
            async with session.request(method, url, json=json, data=data, params=params) as response:
                status, kind = response.status, response.content_type
                if raw and status < 400:
                    return await response.read(), kind
                try:
                    body = await response.json(content_type=None)
                except ValueError:
                    body = (await response.text())[:300]
    except asyncio.TimeoutError:
        raise AIError("سرویس در زمان مقرر جواب نداد. دوباره امتحان کن.")
    except aiohttp.ClientError as exc:
        raise AIError(f"اتصال به سرویس برقرار نشد: {type(exc).__name__}")
    if status >= 400:
        reason = {401: "کلید نامعتبر است.", 403: "دسترسی رد شد (کلید یا منطقه).",
                  404: "مدل یا آدرس پیدا نشد. مدل دیگری انتخاب کن.",
                  429: "محدودیت استفاده رایگان. کمی بعد دوباره امتحان کن."}.get(status, "")
        raise AIError(f"HTTP {status} {reason}\n{_detail(body)}".strip())
    if body is None or isinstance(body, str):
        raise AIError("پاسخ سرویس قابل خواندن نبود.")
    return body


def _detail(body):
    if isinstance(body, list) and body:
        body = body[0]
    if isinstance(body, dict):
        error = body.get("error") or body.get("errors") or body.get("message") or body.get("detail") or body
        if isinstance(error, list) and error:
            error = error[0]
        if isinstance(error, dict):
            error = error.get("message") or error
        body = error
    return str(body or "")[:300]


async def show(event, text):
    """Edit the command message, continuing in new messages when the text is long."""
    text = text or "-"
    await event.edit(text[:4000], parse_mode="", link_preview=False)
    for start in range(4000, len(text), 4000):
        await event.client.send_message(event.chat_id, text[start:start + 4000],
                                        parse_mode=enums.ParseMode.DISABLED)


def spawn(event, work):
    """Run a request in the background so it does not hold a dispatcher worker."""
    async def runner():
        try:
            await asyncio.wait_for(work, 30 * 60)
        except asyncio.TimeoutError:
            await show(event, "زمان درخواست تمام شد.")
        except AIError as exc:
            await show(event, f"خطا: {exc}")
        except Exception as exc:
            client.LOGS.exception("AI request failed")
            await show(event, f"خطا: {type(exc).__name__}: {str(exc)[:300]}")

    task = asyncio.get_running_loop().create_task(runner())
    _TASKS.add(task)
    task.add_done_callback(_TASKS.discard)


# ---------------------------------------------------------------- shared history

def chats(db):
    return db.get_key("AI_CHATS") or []


def current_chat(db):
    cid = db.get_key("AI_CHAT")
    return cid if any(chat["id"] == cid for chat in chats(db)) else None


def new_chat(db):
    """The next message starts a new conversation; old ones stay saved."""
    db.del_key("AI_CHAT")


def history(db, cid):
    return (db.get_key(f"AI_LOG_{cid}") or []) if cid else []


def remember(db, question, answer, by):
    cid = current_chat(db)
    if not cid:
        rows = chats(db)
        cid = max((chat["id"] for chat in rows), default=0) + 1
        db.set_key("AI_CHATS", rows + [{"id": cid, "title": question[:60], "created": int(time.time())}])
        db.set_key("AI_CHAT", cid)
    now = int(time.time())
    db.set_key(f"AI_LOG_{cid}", history(db, cid) + [
        {"role": "user", "text": question, "ts": now},
        {"role": "assistant", "text": answer, "by": by, "ts": now},
    ])


def context(db, question):
    """The newest part of the current conversation plus the new question."""
    messages, size = [], len(question)
    for row in reversed(history(db, current_chat(db))[-CONTEXT_MESSAGES:]):
        size += len(row["text"])
        if size > CONTEXT_CHARS:
            break
        messages.insert(0, {"role": row["role"], "content": row["text"]})
    while messages and messages[0]["role"] != "user":
        messages.pop(0)
    return messages + [{"role": "user", "content": question}]


# ---------------------------------------------------------------- services

class Service:
    """Common commands of a service: help, key, models."""

    kind = ""
    example = ""

    def __init__(self, module, cmd, name, about, base="", key_url="", key_steps=(), limits="",
                 prefer=(), static_models=(), key_db=None, key_parts=("Key",), only=None, model_key=None):
        self.module, self.cmd, self.name, self.about = module, cmd, name, about
        self.base, self.key_url, self.key_steps, self.limits = base, key_url, key_steps, limits
        self.prefer, self.static_models, self.only = prefer, static_models, only
        self.key_parts = key_parts
        self.key_db = key_db or f"AI_KEY_{cmd}"
        self.model_key = model_key or f"AI_MODEL_{cmd}"
        self._default = None

    # ---- keys and models
    def token(self, db):
        value = db.get_key(self.key_db)
        if self.key_url and not value:
            raise AIError(f"اول کلید رایگان را تنظیم کن. راهنما: .{self.cmd}Help")
        return value

    def filter_model(self, model_id):
        if self.only:
            return self.only(model_id)
        return not any(word in model_id.lower() for word in NOT_CHAT)

    async def fetch_models(self, token):
        """OpenAI compatible model list."""
        data = await http("GET", f"{self.base}/models", token=token, timeout=40)
        return [item["id"] for item in data.get("data", data) if self.filter_model(item["id"])]

    async def models(self, db):
        if self.static_models:
            return list(self.static_models)
        found = await self.fetch_models(self.token(db))
        if not found:
            raise AIError("سرویس هیچ مدلی برنگرداند.")
        return found

    async def model(self, db):
        chosen = db.get_key(self.model_key)
        if chosen:
            return chosen
        if not self._default:
            found = await self.models(db)
            self._default = next((m for word in self.prefer for m in found if word.lower() in m.lower()), found[0])
        return self._default

    # ---- commands
    def command(self, pattern, func, **kwargs):
        async def handler(event):
            await func(event)

        handler.__module__ = self.module  # the registry and error reports name the plugin
        client.Command(command=pattern, **kwargs)(handler)

    def register(self):
        SERVICES[self.cmd] = self
        commands = {f"{{CMD}}{self.cmd}Help": {"Help": "Complete usage guide (Persian)."}}
        commands.update(self.main_commands())
        if self.key_url:
            usage = " ".join(f"<{part}>" for part in self.key_parts)
            commands[f"{{CMD}}{self.cmd}Key {usage}"] = {"Help": "Save your free API key (the message is deleted)."}
            commands[f"{{CMD}}{self.cmd}DelKey"] = {"Help": "Remove the saved key."}
            pattern = self.cmd + "Key" + r"\s+(\S+)" * len(self.key_parts)
            self.command(pattern, self.set_key)
            self.command(self.cmd + "DelKey", self.del_key)
        commands[f"{{CMD}}{self.cmd}Models [Search]"] = {"Help": "List the available models."}
        commands[f"{{CMD}}{self.cmd}Model <Number/Name>"] = {"Help": "Choose the model."}
        self.command(self.cmd + r"Models(?:\s+(.+))?", self.list_command)
        self.command(self.cmd + r"Model(?:\s+(.+))?", self.model_command)
        self.command(self.cmd + "Help", self.help_command)
        self.register_main()
        client.HELP.update({self.name: {"Help": f"{self.kind}: {self.name}", "Commands": commands}})
        return self

    async def set_key(self, event):
        values = [event.pattern_match.group(i + 1).strip() for i in range(len(self.key_parts))]
        event.client.DB.set_key(self.key_db, values[0] if len(values) == 1 else values)
        self._default = None
        chat_id = event.chat_id
        await event.delete()  # the command message contains the key
        await event.client.send_message(chat_id, f"کلید {self.name} ذخیره شد.",
                                        parse_mode=enums.ParseMode.DISABLED)

    async def del_key(self, event):
        event.client.DB.del_key(self.key_db)
        await show(event, f"کلید {self.name} حذف شد.")

    async def list_command(self, event):
        async def work():
            query = (event.pattern_match.group(1) or "").strip().lower()
            db = event.client.DB
            found = [m for m in await self.models(db) if query in m.lower()]
            if not found:
                return await show(event, "مدلی پیدا نشد.")
            db.set_key(f"AI_LIST_{self.cmd}", found)
            current = db.get_key(self.model_key) or "پیش‌فرض"
            rows = [f"{number}. {model}" for number, model in enumerate(found, 1)]
            await show(event, f"مدل‌های {self.name} (فعلی: {current})\n\n" + "\n".join(rows)
                       + f"\n\nانتخاب: .{self.cmd}Model شماره")

        await event.edit("در حال دریافت مدل‌ها ...")
        spawn(event, work())

    async def model_command(self, event):
        async def work():
            db = event.client.DB
            value = (event.pattern_match.group(1) or "").strip()
            if not value:
                return await show(event, f"مدل فعلی: {await self.model(db)}\nلیست: .{self.cmd}Models")
            if value.isdigit():
                listed = db.get_key(f"AI_LIST_{self.cmd}") or await self.models(db)
                if not 1 <= int(value) <= len(listed):
                    return await show(event, f"شماره نادرست است. لیست: .{self.cmd}Models")
                chosen = listed[int(value) - 1]
            else:
                chosen = next((m for m in await self.models(db) if m.lower() == value.lower()), None)
                if not chosen:
                    return await show(event, f"این مدل در لیست نیست. لیست: .{self.cmd}Models")
            db.set_key(self.model_key, chosen)
            await show(event, f"مدل {self.name}: {chosen}")

        await event.edit("...")
        spawn(event, work())

    def guide(self):
        c = "." + self.cmd
        lines = [f"راهنمای {self.name}", self.about, ""]
        if self.key_url:
            usage = " ".join(f"<{part}>" for part in self.key_parts)
            lines += ["گرفتن کلید رایگان:", f"آدرس: {self.key_url}"]
            lines += [f"{number}. {step}" for number, step in enumerate(self.key_steps, 1)]
            lines += [f"ثبت کلید: {c}Key {usage}", "(پیام حاوی کلید خودکار حذف می‌شود)", f"حذف کلید: {c}DelKey", ""]
        else:
            lines += ["کلید لازم ندارد.", ""]
        lines += ["استفاده:"] + self.usage()
        lines += ["", "انتخاب مدل:", f"{c}Models  لیست مدل‌ها", f"{c}Models qwen  جستجو در لیست",
                  f"{c}Model 2  انتخاب با شماره یا نام", f"{c}Model  نمایش مدل فعلی"]
        if self.limits:
            lines += ["", "محدودیت‌ها: " + self.limits]
        lines += ["", "تاریخچه (مشترک بین همه چت‌ها و سرویس‌ها):", ".AiNew  گفتگوی جدید",
                  ".AiChats  لیست گفتگوها", ".AiOpen 3  ادامه گفتگوی شماره ۳", ".AiExport  دریافت فایل گفتگو",
                  "", "همه سرویس‌ها: .AiHelp"]
        return "\n".join(lines)

    async def help_command(self, event):
        await show(event, self.guide())

    # filled by the subclasses
    def main_commands(self):
        return {}

    def register_main(self):
        pass

    def usage(self):
        return []


class ChatService(Service):
    kind = "AI chat"

    async def complete(self, token, model, messages):
        """OpenAI compatible chat completion."""
        data = await http("POST", f"{self.base}/chat/completions", token=token,
                          json={"model": model, "messages": messages}, timeout=180)
        content = ((data.get("choices") or [{}])[0].get("message") or {}).get("content")
        if isinstance(content, list):
            content = "".join(part.get("text", "") for part in content
                              if isinstance(part, dict) and part.get("type") == "text")
        return content

    def main_commands(self):
        return {f"{{CMD}}{self.cmd} <Text>": {"Help": f"Ask {self.name}. Reply to a message to include it."}}

    def register_main(self):
        self.command(self.cmd + r"(?:\s+([\s\S]+))?", self.ask_command)

    def usage(self):
        c = "." + self.cmd
        return [f"{c} سلام، خودت را معرفی کن", f"ریپلای روی یک پیام + {c} خلاصه‌اش کن",
                f"ریپلای روی یک پیام + {c}  (متن همان پیام پرسیده می‌شود)"]

    async def ask_command(self, event):
        question = (event.pattern_match.group(1) or "").strip()
        reply = event.reply_message
        quoted = (reply.raw_text or "").strip() if reply else ""
        if quoted:
            question = f"{question}\n\n{quoted}" if question else quoted
        if not question:
            return await show(event, f"متن سوال را بنویس. راهنما: .{self.cmd}Help")

        async def work():
            db = event.client.DB
            token, model = self.token(db), await self.model(db)
            async with _LOCKS.setdefault(id(event.client), asyncio.Lock()):
                answer = await self.complete(token, model, context(db, question))
                answer = re.sub(r"<think>[\s\S]*?</think>", "", str(answer or "")).strip()
                if not answer:
                    raise AIError("پاسخ خالی بود. مدل دیگری انتخاب کن.")
                remember(db, question, answer, f"{self.name} / {model}")
            await show(event, f"{self.name} | {model}\n\n{answer}")

        await event.edit(f"{self.name}: در حال فکر کردن ...")
        spawn(event, work())


class ImageService(Service):
    kind = "AI image"

    async def generate(self, event, token, model, prompt):
        """Return the image bytes."""
        raise NotImplementedError

    def main_commands(self):
        return {f"{{CMD}}{self.cmd} <Prompt>": {"Help": f"Create an image with {self.name}."}}

    def register_main(self):
        self.command(self.cmd + r"(?:\s+([\s\S]+))?", self.draw_command)

    def usage(self):
        c = "." + self.cmd
        return [f"{c} a red fox in the snow, detailed, cinematic",
                f"ریپلای روی یک متن + {c}", "متن انگلیسی معمولا نتیجه بهتری می‌دهد."]

    async def draw_command(self, event):
        prompt = (event.pattern_match.group(1) or "").strip()
        if not prompt and event.reply_message:
            prompt = (event.reply_message.raw_text or "").strip()
        if not prompt:
            return await show(event, f"توضیح عکس را بنویس. راهنما: .{self.cmd}Help")

        async def work():
            from PIL import Image

            db = event.client.DB
            token, model = self.token(db), await self.model(db)
            content = await self.generate(event, token, model, prompt)
            folder = tempfile.mkdtemp()
            try:
                source, target = os.path.join(folder, "source"), os.path.join(folder, "image.jpg")
                with open(source, "wb") as stream:
                    stream.write(content)
                try:
                    Image.open(source).convert("RGB").save(target, quality=95)
                except OSError:
                    raise AIError("سرویس عکس معتبری برنگرداند.")
                await event.client.send_file(event.chat_id, target,
                                             caption=f"{self.name} | {model}\n{prompt[:800]}")
            finally:
                shutil.rmtree(folder, ignore_errors=True)
            remember(db, f"[درخواست عکس] {prompt}", "[عکس ساخته و ارسال شد]", f"{self.name} / {model}")
            await event.delete()

        await event.edit(f"{self.name}: در حال ساخت عکس ...")
        spawn(event, work())


class MediaService(Service):
    """A service that reads the replied media and answers with text."""

    wanted = ""

    def filename(self, reply):
        raise NotImplementedError

    async def process(self, token, model, path, text):
        raise NotImplementedError

    def main_commands(self):
        return {f"{{CMD}}{self.cmd}{self.example}": {"Help": f"Reply to {self.wanted}.", "Reply": [self.wanted]}}

    def register_main(self):
        self.command(self.cmd + r"(?:\s+([\s\S]+))?", self.media_command)

    async def media_command(self, event):
        reply = event.reply_message
        name = self.filename(reply) if reply else None
        if not name:
            return await show(event, f"این دستور را روی {self.wanted} ریپلای کن. راهنما: .{self.cmd}Help")
        if (reply.file and reply.file.size or 0) > 20 * 1024 * 1024:
            return await show(event, "حجم فایل بیشتر از ۲۰ مگابایت است.")
        text = (event.pattern_match.group(1) or "").strip()

        async def work():
            db = event.client.DB
            token, model = self.token(db), await self.model(db)
            folder = tempfile.mkdtemp()
            try:
                path = await reply.download_media(os.path.join(folder, name))
                question, answer = await self.process(token, model, path, text)
            finally:
                shutil.rmtree(folder, ignore_errors=True)
            if not answer:
                raise AIError("پاسخ خالی بود.")
            remember(db, question, answer, f"{self.name} / {model}")
            await show(event, f"{self.name} | {model}\n\n{answer}")

        await event.edit(f"{self.name}: در حال پردازش ...")
        spawn(event, work())


class VisionService(MediaService):
    kind = "AI vision"
    wanted = "a photo"
    example = " [Question]"

    def filename(self, reply):
        if reply.photo:
            return "photo.jpg"
        document = reply.document
        if document and str(document.mime_type).startswith("image/"):
            return "photo.img"
        return None

    def usage(self):
        c = "." + self.cmd
        return [f"ریپلای روی عکس + {c}  (توضیح عکس)", f"ریپلای روی عکس + {c} متن داخل عکس چیست؟"]

    async def process(self, token, model, path, text):
        from PIL import Image

        target = path + ".small.jpg"
        picture = Image.open(path).convert("RGB")
        picture.thumbnail((1280, 1280))
        picture.save(target, quality=90)
        with open(target, "rb") as stream:
            encoded = base64.b64encode(stream.read()).decode()
        question = text or "این عکس را به فارسی توضیح بده."
        data = await http("POST", f"{self.base}/chat/completions", token=token, json={
            "model": model,
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": question},
                {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + encoded}},
            ]}],
        }, timeout=180)
        answer = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        return f"[عکس] {question}", re.sub(r"<think>[\s\S]*?</think>", "", answer).strip()


class SttService(MediaService):
    kind = "AI speech to text"
    wanted = "a voice, audio or video"

    def filename(self, reply):
        if reply.voice:
            return "voice.ogg"
        if reply.video or reply.video_note:
            return "video.mp4"
        media = reply.audio or reply.document
        if media and (reply.audio or str(media.mime_type).startswith(("audio/", "video/"))):
            extension = os.path.splitext(media.file_name or "")[1].lower()
            return "audio" + (extension or ".mp3")
        return None

    def filter_model(self, model_id):
        return "whisper" in model_id.lower()

    def usage(self):
        c = "." + self.cmd
        return [f"ریپلای روی ویس، آهنگ یا ویدیو + {c}", f"{c} fa  (تعیین زبان فایل، اختیاری)",
                "متن در تاریخچه ذخیره می‌شود؛ بعدش مثلا .OVH خلاصه‌اش کن"]

    async def process(self, token, model, path, text):
        with open(path, "rb") as stream:
            form = aiohttp.FormData()
            form.add_field("file", stream, filename=os.path.basename(path))
            form.add_field("model", model)
            if re.fullmatch("[a-z]{2}", text.lower()):
                form.add_field("language", text.lower())
            data = await http("POST", f"{self.base}/audio/transcriptions", token=token, data=form, timeout=300)
        return "[تبدیل صدا به متن]", (data.get("text") or "").strip()


def url_quote(text):
    return quote(text, safe="")
