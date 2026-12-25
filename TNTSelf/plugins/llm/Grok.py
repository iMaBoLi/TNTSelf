"""xAI Grok with your own API key."""
import base64

from TNTSelf.functions import llm


class Grok(llm.ResponsesService):
    image_prefer = ("grok-imagine-image-2.0", "grok-imagine-image")
    default_voice = "eve"

    async def draw(self, token, model, prompt, source=None):
        body = {"model": model, "prompt": prompt, "response_format": "b64_json"}
        path = "generations"
        if source:
            path = "edits"
            body["image"] = {"url": llm.data_url(source[0], source[1]), "type": "image_url"}
        data = await llm.request("POST", f"{self.base}/images/{path}", self.headers(token), json=body)
        return base64.b64decode(data["data"][0]["b64_json"])

    async def speak(self, token, voice, text):
        content = await llm.request("POST", f"{self.base}/tts", self.headers(token),
                                    json={"text": text, "voice_id": voice, "language": "auto"}, raw=True)
        return content, "mp3"

    def extra_commands(self):
        return {f"{self.cmd}X <Text>": ("To Search The Posts Of X ( Twitter ) With Grok.",
                                        self.cmd + r"X(?:\s+([\s\S]+))?", self.x_command)}

    async def x_command(self, event):
        await self.converse(event, web=True, tools=({"type": "x_search"},))

    async def run(self, db, messages, system=None, files=(), web=False, tools=None):
        if not tools:
            return await super().run(db, messages, system=system, files=files, web=web)
        answer, sources, _ = await self.chat(self.token(db), await self.model(db), messages,
                                             system=system, files=files, tools=tools)
        return answer, sources


Grok(
    __name__, "Grok", "AI Grok", "xAI Grok Models: Chat, Web And X Search, Images And Text To Voice.",
    base="https://api.grok.com/v1",
    key_url="https://console.x.ai",
    key_steps=("Sign In To The xAI Console", "Add Billing Credit", "Create And Copy An API Key"),
    limits="Paid Service, Every Request Uses Your Credit.",
    prefer=("grok-4.7", "grok-4"),
    only=lambda m: m.startswith("grok") and not any(word in m for word in ("imagine", "voice", "tts", "stt")),
).register()
