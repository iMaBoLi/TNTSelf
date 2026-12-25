"""Google Gemini native API: search, files, voice, video and images."""
import base64

from TNTSelf.functions import llm
from TNTSelf.functions.aihub import AIError

OTHER = ("image", "tts", "live", "embed", "audio", "robotics", "computer", "transcribe", "decision")


class GeminiPro(llm.LLMService):
    accepts = ("image/", "audio/", "video/", "application/pdf")
    image_prefer = ("gemini-nano-banana-3", "nano-banana", "flash-image")
    default_voice = "Kore"

    def headers(self, token):
        return {"x-goog-api-key": token}

    async def all_models(self, token):
        data = await llm.request("GET", f"{self.base}/models?pageSize=200", self.headers(token), timeout=40)
        return [item["name"].removeprefix("models/") for item in data.get("models", [])]

    async def fetch_models(self, token):
        return [name for name in await self.all_models(token) if self.filter_model(name)]

    async def generate(self, token, model, body):
        data = await llm.request("POST", f"{self.base}/models/{model}:generateContent",
                                 self.headers(token), json=body)
        candidate = (data.get("candidates") or [{}])[0]
        parts = (candidate.get("content") or {}).get("parts") or []
        if not parts:
            reason = candidate.get("finishReason") or (data.get("promptFeedback") or {}).get("blockReason")
            raise AIError(f"The Answer Was Empty ( {reason or 'Unknown'} )")
        return data, candidate, parts

    async def chat(self, token, model, messages, system=None, files=(), web=False):
        contents = [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
                    for m in messages]
        contents[-1]["parts"] += [{"inline_data": {"mime_type": mime, "data": llm.b64(content)}}
                                  for mime, content, _ in files]
        body = {"contents": contents}
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        if web:
            body["tools"] = [{"google_search": {}}]
        data, candidate, parts = await self.generate(token, model, body)
        chunks = (candidate.get("groundingMetadata") or {}).get("groundingChunks") or []
        return ("".join(p.get("text", "") for p in parts if not p.get("thought")),
                [(chunk.get("web") or {}).get("uri") for chunk in chunks],
                (data.get("usageMetadata") or {}).get("totalTokenCount"))

    async def media(self, token, model, body, missing):
        _, _, parts = await self.generate(token, model, body)
        for part in parts:
            blob = part.get("inlineData") or part.get("inline_data")
            if blob and not part.get("thought"):
                return base64.b64decode(blob["data"])
        raise AIError(missing)

    async def draw(self, token, model, prompt, source=None):
        parts = [{"text": prompt}]
        if source:
            parts.append({"inline_data": {"mime_type": source[0], "data": llm.b64(source[1])}})
        return await self.media(token, model, {"contents": [{"parts": parts}]},
                                "The Service Returned No Valid Image.")

    async def speak(self, token, voice, text):
        body = {"contents": [{"role": "user", "parts": [{"text": text}]}],
                "generationConfig": {"responseModalities": ["AUDIO"],
                                     "speechConfig": {"voiceConfig": {"voice": voice}}}}
        content = await self.media(token, "gemini-3.8-flash-tts", body, "The Service Returned No Audio.")
        return llm.as_wav(content), "wav"


GeminiPro(
    __name__, "Gem", "AI Gemini Pro",
    "Full Gemini API: Google Search, Photos, PDF, Voice, Video, Image Creation And Text To Voice.",
    base="https://generativelanguage.googleapis.com/v1beta",
    key_url="https://aistudio.google.com/apikey",
    key_steps=("Sign In With A Google Account", "Click Create API Key", "Copy The Key"),
    limits="The Free Plan Is Limited. Some Models Need Billing.",
    prefer=("gemini-3.8-flash", "gemini-4-carbon", "flash"),
    only=lambda m: m.startswith("gemini") and not any(word in m for word in OTHER),
    key_db="GEMINI_APIKEY",  # shared with .Gemini
).register()
