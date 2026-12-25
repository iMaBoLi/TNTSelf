"""OpenAI (ChatGPT) with your own API key."""
import base64

import aiohttp

from TNTSelf.functions import aihub, llm

OTHER = ("image", "audio", "realtime", "tts", "transcribe", "embed", "search", "moderation",
         "whisper", "dall-e", "sora", "live", "instruct", "babbage", "davinci", "decision")


class Gpt(llm.ResponsesService):
    accepts = ("image/", "application/pdf")
    image_prefer = ("gpt-image-2.6-flare", "gpt-image-2.6", "gpt-image-2.5")

    async def draw(self, token, model, prompt, source=None):
        if source:
            form = aiohttp.FormData()
            form.add_field("model", model)
            form.add_field("prompt", prompt)
            form.add_field("image", source[1], filename=source[2], content_type=source[0])
            data = await llm.request("POST", f"{self.base}/images/edits", self.headers(token), data=form)
        else:
            data = await llm.request("POST", f"{self.base}/images/generations", self.headers(token),
                                     json={"model": model, "prompt": prompt})
        return base64.b64decode(data["data"][0]["b64_json"])

    def extra_commands(self):
        return {f"{self.cmd}Text": ("To Convert A Voice, Music Or Video To Text ( By Reply ).",
                                    self.cmd + "Text", self.text_command)}

    async def text_command(self, event):
        reply = event.reply_message

        async def work():
            _, files = await llm.read_reply(reply)
            source = next((f for f in files if f[0].startswith(("audio/", "video/"))), None)
            if not source:
                return await aihub.show(event, "Reply To A Voice, Audio Or Video.")
            db = event.client.DB
            form = aiohttp.FormData()
            form.add_field("model", "gpt-transcribe")
            form.add_field("file", source[1], filename=source[2], content_type=source[0])
            data = await llm.request("POST", f"{self.base}/audio/transcriptions",
                                     self.headers(self.token(db)), data=form)
            answer = (data.get("text") or "").strip() or "-"
            aihub.remember(db, "[Speech To Text]", answer, f"{self.name} / gpt-transcribe")
            await aihub.show(event, aihub.answer_text(self.name, "gpt-transcribe", answer))

        await event.edit(f"**֍ {self.name} Is Processing The File . . .**")
        aihub.spawn(event, work())


Gpt(
    __name__, "GPT", "AI ChatGPT", "OpenAI Models: Chat, Web Search, Files, Images And Speech To Text.",
    base="https://api.openai.com/v1",
    key_url="https://platform.openai.com/api-keys",
    key_steps=("Sign In To OpenAI Platform", "Add Billing Credit", "Create And Copy An API Key"),
    limits="Paid Service, Every Request Uses Your Credit.",
    prefer=("gpt-6.2-sol", "gpt-6-luna", "gpt-6", "gpt-5"),
    only=lambda m: m.startswith(("gpt-", "o1", "o3", "o4")) and not any(word in m for word in OTHER),
).register()
