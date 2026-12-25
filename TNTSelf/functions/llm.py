"""Shared engine of the API key AI plugins in TNTSelf/plugins/llm.

Every provider is an ``aihub.ChatService``, so Summary, Suggest, Secretary and Do
use it too and it shares the AI chat history.

Other plugins use the same AIs with::

    from TNTSelf.functions import llm
    answer, name = await llm.ask(event.client.DB, "Question", system="Rules")
"""
import asyncio
import base64
import io
import os
import re
import shutil
import tempfile
import wave
from html import escape

import aiohttp

from TNTSelf import client
from TNTSelf.functions import aiassist, aihub
from TNTSelf.functions.aihub import AIError, show

PROVIDERS = {}
MAX_FILE = 15 * 1024 * 1024
MAX_FILE_TEXT = 30000
TEXT_TYPES = (".txt", ".md", ".py", ".js", ".ts", ".json", ".csv", ".log", ".html", ".css", ".xml",
              ".yml", ".yaml", ".toml", ".ini", ".sh", ".sql", ".java", ".c", ".cpp", ".h", ".go",
              ".rs", ".php", ".kt", ".swift", ".srt")

BUILTIN_SKILLS = {
    "fix": "Fix the spelling, grammar and punctuation. Keep the language and meaning. Return only the fixed text.",
    "fa": "Translate the text to fluent Persian. Return only the translation.",
    "en": "Translate the text to fluent English. Return only the translation.",
    "sum": "Summarize the text in short bullet points, in the language of the text.",
    "explain": "Explain the content simply and clearly, in the language of the text.",
    "reply": "Write a short natural reply to this message, in its language. Return only the reply.",
    "formal": "Rewrite the text in a polite formal tone, in its language. Return only the text.",
    "code": "Review the code: explain what it does, list the bugs and give the fixed code.",
}


async def request(method, url, headers, json=None, data=None, timeout=240, raw=False):
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=timeout)) as session:
            async with session.request(method, url, headers=headers, json=json, data=data) as response:
                status = response.status
                if raw and status < 400:
                    return await response.read()
                try:
                    body = await response.json(content_type=None)
                except ValueError:
                    body = (await response.text())[:300]
    except asyncio.TimeoutError:
        raise AIError("The Service Did Not Respond In Time. Try Again.")
    except aiohttp.ClientError as exc:
        raise AIError(f"Could Not Connect To The Service ( {type(exc).__name__} )")
    if status >= 400:
        reason = {401: "The API Key Is Invalid.", 402: "The Account Balance Is Not Enough.",
                  403: "Access Is Denied. Check Your Key Or Region.",
                  404: "The Model Was Not Found. Choose Another Model.",
                  429: "The Rate Limit Or Balance Was Reached. Try Again Later."}.get(status, "")
        raise AIError(f"HTTP {status} {reason}\n{aihub._detail(body)}".strip())
    if not isinstance(body, dict):
        raise AIError("The Service Response Could Not Be Read.")
    return body


def b64(content):
    return base64.b64encode(content).decode()


def data_url(mime, content):
    return f"data:{mime};base64,{b64(content)}"


def as_wav(content):
    """Wrap headerless 24 kHz PCM in a WAV container."""
    if content[:4] == b"RIFF":
        return content
    stream = io.BytesIO()
    with wave.open(stream, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(24000)
        sound.writeframes(content)
    return stream.getvalue()


async def read_reply(reply):
    """Return ``(text, files)`` of a replied message. A file is ``(mime, bytes, name)``."""
    if not reply:
        return "", []
    text = (reply.text or reply.caption or "").strip()
    media = reply.photo or reply.document or reply.voice or reply.audio or reply.video or reply.video_note
    if not media:
        return text, []
    if (getattr(media, "file_size", 0) or 0) > MAX_FILE:
        raise AIError("The File Is Larger Than 15 MB.")
    name = getattr(media, "file_name", None) or "file"
    mime = str(getattr(media, "mime_type", "") or "")
    if reply.photo:
        mime, name = "image/jpeg", "photo.jpg"
    elif reply.voice:
        mime, name = "audio/ogg", "voice.ogg"
    elif reply.video_note:
        mime, name = "video/mp4", "video.mp4"
    stream = await reply.download_media(in_memory=True)
    content = bytes(stream.getbuffer())
    if mime.startswith("text/") or name.lower().endswith(TEXT_TYPES):
        body = content.decode("utf-8", "replace")[:MAX_FILE_TEXT]
        return f"{text}\n\nFile {name}:\n{body}".strip(), []
    if mime.startswith("image/"):
        from PIL import Image
        picture = Image.open(io.BytesIO(content)).convert("RGB")
        picture.thumbnail((1568, 1568))
        small = io.BytesIO()
        picture.save(small, "JPEG", quality=90)
        return text, [("image/jpeg", small.getvalue(), "photo.jpg")]
    return text, [(mime or "application/octet-stream", content, name)]


def with_sources(answer, sources):
    rows = list(dict.fromkeys(url for url in sources if url))[:8]
    if not rows:
        return answer
    return answer + "\n\n֍ Sources:\n" + "\n".join(f"{number}. {url}" for number, url in enumerate(rows, 1))


def skills(db):
    return {**BUILTIN_SKILLS, **(db.get_key("AI_SKILLS") or {})}


def default_provider(db):
    """The chosen service if it has a key, otherwise the first provider with a key."""
    ready = [s for s in PROVIDERS.values() if db.get_key(s.key_db)]
    preferred = db.get_key("AI_ASSIST")
    return next((s for s in ready if s.cmd == preferred), ready[0] if ready else None)


async def ask(db, prompt, system=None, provider=None, files=(), web=False):
    """One-off question for any feature. Return ``(answer, service name)``."""
    service = PROVIDERS.get(provider) if provider else default_provider(db)
    if service:
        answer, sources = await service.run(db, [{"role": "user", "content": prompt}],
                                            system=system, files=files, web=web)
        return with_sources(answer, sources), service.name
    if provider or files or web:
        raise AIError(f"Save An API Key First. Guide: {client.CMD}AiHelp")
    return await aiassist.ask(db, system or "", prompt)


async def run_skill(event, service, name, text):
    """Run a saved instruction on the typed text or the replied message."""
    db = event.client.DB
    instruction = skills(db).get(name.lower())
    if not instruction:
        return await show(event, f"The Skill Was Not Found.\n\n֍ All Skills: {client.CMD}SkillList")
    reply = event.reply_message

    async def work():
        quoted, files = await read_reply(reply)
        content = "\n\n".join(part for part in (text, quoted) if part)
        if not content and not files:
            return await show(event, "Write A Text Or Reply To A Message.")
        answer, by = await ask(db, content or "Do It On This File.", system=instruction,
                               provider=service.cmd if service else None, files=files)
        await show(event, f"AI Skill: {name}\n֍ Service: {by}\n\n{answer}")

    await event.edit("**֍ AI Is Thinking . . .**")
    aihub.spawn(event, work())


class LLMService(aihub.ChatService):
    kind = "AI Chat"
    web = True
    accepts = ("image/",)
    image_prefer = ()
    voices_key = ""
    default_voice = ""

    # ---------------------------------------------------------------- provider API
    def headers(self, token):
        return {"Authorization": f"Bearer {token}"}

    async def chat(self, token, model, messages, system=None, files=(), web=False):
        """Return ``(answer, source urls, used tokens)``."""
        raise NotImplementedError

    async def draw(self, token, model, prompt, source=None):
        """Return the image bytes. ``source`` is the image to edit."""
        raise NotImplementedError

    async def speak(self, token, voice, text):
        """Return ``(audio bytes, file extension)``."""
        raise NotImplementedError

    async def fetch_models(self, token):
        data = await request("GET", f"{self.base}/models", self.headers(token), timeout=40)
        return [item["id"] for item in data.get("data", []) if self.filter_model(item["id"])]

    async def all_models(self, token):
        data = await request("GET", f"{self.base}/models", self.headers(token), timeout=40)
        return [item["id"] for item in data.get("data", [])]

    # ---------------------------------------------------------------- shared logic
    def token(self, db):
        value = db.get_key(self.key_db)
        if not value:
            raise AIError(f"Save Your API Key First. Guide: {client.CMD}{self.cmd}Help")
        return value

    async def run(self, db, messages, system=None, files=(), web=False, model=None):
        for mime, _, _ in files:
            if not mime.startswith(self.accepts):
                raise AIError(f"{self.name} Does Not Accept This File Type.")
        role = db.get_key(f"AI_ROLE_{self.cmd}")
        system = "\n\n".join(part for part in (role, system) if part) or None
        answer, sources, used = await self.chat(self.token(db), model or await self.model(db), messages,
                                                system=system, files=files, web=web)
        answer = re.sub(r"<think>[\s\S]*?</think>", "", str(answer or "")).strip()
        if not answer:
            raise AIError("The Answer Was Empty. Try Another Model.")
        stats = db.get_key(f"AI_STATS_{self.cmd}") or {}
        db.set_key(f"AI_STATS_{self.cmd}", {"requests": stats.get("requests", 0) + 1,
                                            "tokens": stats.get("tokens", 0) + int(used or 0)})
        return answer, sources

    async def complete(self, token, model, messages):
        """Used by Summary, Suggest, Secretary and Do through ``aiassist``."""
        return (await self.chat(token, model, messages))[0]

    async def converse(self, event, web=False, **options):
        question = (event.pattern_match.group(1) or "").strip()
        reply = event.reply_message
        if not question and not reply:
            return await show(event, f"Write Your Question.\n\n֍ Guide: {client.CMD}{self.cmd}Help")

        async def work():
            db = event.client.DB
            quoted, files = await read_reply(reply)
            prompt = "\n\n".join(part for part in (question, quoted) if part)
            if not prompt and not files:
                return await show(event, "Write Your Question.")
            prompt = prompt or "Describe This File."
            async with aihub._LOCKS.setdefault(id(event.client), asyncio.Lock()):
                answer, sources = await self.run(db, aihub.context(db, prompt), files=files, web=web, **options)
                model = options.get("model") or await self.model(db)
                answer = with_sources(answer, sources)
                saved = f"[{files[0][2]}] {prompt}" if files else prompt
                aihub.remember(db, saved, answer, f"{self.name} / {model}")
            await show(event, aihub.answer_text(self.name, model, answer))

        await event.edit(f"**֍ {self.name} Is {'Searching' if web else 'Thinking'} . . .**")
        aihub.spawn(event, work())

    async def pick(self, db, key, prefer, fallback):
        """Saved model of an extra feature, else the best one the account can use."""
        chosen = db.get_key(key)
        if chosen:
            return chosen
        found = await self.all_models(self.token(db))
        return next((m for word in prefer for m in found if word in m.lower()), fallback)

    # ---------------------------------------------------------------- commands
    def extra_commands(self):
        """``{suffix usage: (help, regex, handler)}`` added by a provider."""
        return {}

    def all_commands(self):
        cmd = self.cmd
        rows = {f"{cmd} <Text>": (f"To Ask {self.name} ( Reply To A Message Or File ).",
                                  cmd + r"(?:\s+([\s\S]+))?", self.ask_command)}
        if self.web:
            rows[f"{cmd}Web <Text>"] = ("To Ask With Live Web Search And Sources.",
                                        cmd + r"Web(?:\s+([\s\S]+))?", self.web_command)
        rows[f"{cmd}Role <Text-Off>"] = (f"To Set The Permanent Personality Of {self.name}.",
                                         cmd + r"Role(?:\s+([\s\S]+))?", self.role_command)
        rows[f"{cmd}Skill <Name> <Text>"] = (f"To Run A Skill With {self.name}.",
                                             cmd + r"Skill\s+(\w+)(?:\s+([\s\S]+))?", self.skill_command)
        rows[f"{cmd}Status"] = ("To Get The Settings And Usage.", cmd + "Status", self.status_command)
        if self.image_prefer:
            rows[f"{cmd}Img <Prompt>"] = ("To Create An Image ( Reply To A Photo To Edit It ).",
                                          cmd + r"Img(?:\s+([\s\S]+))?", self.image_command)
            rows[f"{cmd}ImgModel <Name-Auto>"] = ("To Choose The Image Model.",
                                                  cmd + r"ImgModel(?:\s+(\S+))?", self.image_model_command)
        if self.default_voice:
            rows[f"{cmd}Say <Text>"] = ("To Convert Text To Voice.", cmd + r"Say(?:\s+([\s\S]+))?", self.say_command)
            rows[f"{cmd}Voice <Name>"] = (f"To Set The Voice, e.g. {self.default_voice}.",
                                          cmd + r"Voice(?:\s+(\w+))?", self.voice_command)
        rows.update(self.extra_commands())
        return rows

    def main_commands(self):
        return {f"{{CMD}}{usage}": {"Help": row[0]} for usage, row in self.all_commands().items()}

    def register_main(self):
        for _, pattern, handler in self.all_commands().values():
            self.command(pattern, handler)

    def guide(self):
        c = client.CMD
        lines = [f"{self.name} Guide", "", self.about, "", f"֍ Get A Key: {self.key_url}"]
        lines += [f"{number}. {step}" for number, step in enumerate(self.key_steps, 1)]
        lines += ["", f"֍ Save Key: {c}{self.cmd}Key <Key>", "( The Message With The Key Is Deleted Automatically )",
                  f"֍ Remove Key: {c}{self.cmd}DelKey", "", "֍ Commands:"]
        lines += [f"• {c}{usage}\n   {row[0]}" for usage, row in self.all_commands().items()]
        lines += ["", "֍ Models:", f"• {c}{self.cmd}Models  ( List )", f"• {c}{self.cmd}Model 2  ( Select )", "",
                  "֍ Limits: " + self.limits, "",
                  f"֍ Use It In Summary, Suggest, Secretary And Do: {c}SummaryAi {self.cmd}",
                  f"֍ Skills: {c}SkillList", f"֍ New Chat: {c}AiNew"]
        return "\n".join(lines)

    async def ask_command(self, event):
        await self.converse(event)

    async def web_command(self, event):
        await self.converse(event, web=True)

    async def role_command(self, event):
        db, value = event.client.DB, (event.pattern_match.group(1) or "").strip()
        key = f"AI_ROLE_{self.cmd}"
        if not value:
            return await show(event, f"{self.name}\n֍ Role: {db.get_key(key) or 'Off'}")
        if value.lower() == "off":
            db.del_key(key)
            return await show(event, f"The {self.name} Role Has Been Removed.")
        db.set_key(key, value[:4000])
        await show(event, f"The {self.name} Role Has Been Saved.")

    async def skill_command(self, event):
        await run_skill(event, self, event.pattern_match.group(1), (event.pattern_match.group(2) or "").strip())

    async def status_command(self, event):
        db = event.client.DB
        stats = db.get_key(f"AI_STATS_{self.cmd}") or {}
        await show(event, f"{self.name} Status\n֍ Key: {'✅' if db.get_key(self.key_db) else '❌'}\n"
                          f"֍ Model: {db.get_key(self.model_key) or 'Auto'}\n"
                          f"֍ Role: {db.get_key(f'AI_ROLE_{self.cmd}') or 'Off'}\n"
                          f"֍ Requests: {stats.get('requests', 0)}\n֍ Used Tokens: {stats.get('tokens', 0)}")

    async def send_bytes(self, event, content, filename, **kwargs):
        folder = tempfile.mkdtemp()
        try:
            path = os.path.join(folder, filename)
            with open(path, "wb") as stream:
                stream.write(content)
            await event.client.send_file(event.chat_id, path, **kwargs)
        finally:
            shutil.rmtree(folder, ignore_errors=True)
        await event.delete()

    async def image_command(self, event):
        prompt = (event.pattern_match.group(1) or "").strip()
        reply = event.reply_message

        async def work():
            db = event.client.DB
            quoted, files = await read_reply(reply)
            text = prompt or quoted
            if not text:
                return await show(event, f"Describe The Image You Want.\n\n֍ Guide: {client.CMD}{self.cmd}Help")
            source = next((item for item in files if item[0].startswith("image/")), None)
            model = await self.pick(db, f"AI_IMG_{self.cmd}", self.image_prefer, self.image_prefer[0])
            content = await self.draw(self.token(db), model, text, source)
            await self.send_bytes(event, content, "image.png", parse_mode="html",
                                  caption=(f"<b>֍ {escape(self.name)}</b>\n<b>֍ Model:</b> {escape(model)}\n"
                                           f"<b>֍ Prompt:</b> {escape(text[:800])}"))

        await event.edit(f"**֍ {self.name} Is Creating The Image . . .**")
        aihub.spawn(event, work())

    async def image_model_command(self, event):
        db, value = event.client.DB, (event.pattern_match.group(1) or "").strip()
        key = f"AI_IMG_{self.cmd}"
        if value.lower() == "auto":
            db.del_key(key)
        elif value:
            db.set_key(key, value)
        await show(event, f"{self.name}\n֍ Image Model: {db.get_key(key) or 'Auto'}")

    async def say_command(self, event):
        text = (event.pattern_match.group(1) or "").strip()
        if not text and event.reply_message:
            text = (event.reply_message.text or event.reply_message.caption or "").strip()
        if not text:
            return await show(event, "Write A Text Or Reply To A Message.")

        async def work():
            db = event.client.DB
            voice = db.get_key(f"AI_VOICE_{self.cmd}") or self.default_voice
            content, extension = await self.speak(self.token(db), voice, text[:4000])
            await self.send_bytes(event, content, f"voice.{extension}", caption=f"**֍ {self.name} ( {voice} )**")

        await event.edit(f"**֍ {self.name} Is Creating The Voice . . .**")
        aihub.spawn(event, work())

    async def voice_command(self, event):
        db, value = event.client.DB, event.pattern_match.group(1)
        key = f"AI_VOICE_{self.cmd}"
        if value:
            db.set_key(key, value)
        await show(event, f"{self.name}\n֍ Voice: {db.get_key(key) or self.default_voice}")

    def register(self):
        PROVIDERS[self.cmd] = self
        return super().register()


class ResponsesService(LLMService):
    """Providers with the OpenAI Responses API."""

    web_tools = ({"type": "web_search"},)

    def file_part(self, mime, content, name):
        if mime.startswith("image/"):
            return {"type": "input_image", "image_url": data_url(mime, content)}
        return {"type": "input_file", "filename": name, "file_data": data_url(mime, content)}

    async def chat(self, token, model, messages, system=None, files=(), web=False, tools=None):
        items = [dict(message) for message in messages]
        if files:
            items[-1]["content"] = [{"type": "input_text", "text": items[-1]["content"]},
                                    *[self.file_part(*item) for item in files]]
        body = {"model": model, "input": items}
        if system:
            body["instructions"] = system
        if web or tools:
            body["tools"] = list(tools or self.web_tools)
        data = await request("POST", f"{self.base}/responses", self.headers(token), json=body)
        texts, sources = [], []
        for item in data.get("output") or []:
            if item.get("type") != "message":
                continue
            for part in item.get("content") or []:
                if part.get("type") == "output_text":
                    texts.append(part.get("text", ""))
                    sources += [note.get("url") for note in part.get("annotations") or []]
        sources += [url for url in data.get("citations") or [] if isinstance(url, str)]
        return "".join(texts), sources, (data.get("usage") or {}).get("total_tokens")
