"""Pollinations anonymous text API."""
from TNTSelf.functions import aihub


class Pollinations(aihub.ChatService):
    async def fetch_models(self, token):
        data = await aihub.http("GET", "https://text.pollinations.ai/models", timeout=40)
        return ["openai" if "openai" in item.get("aliases", []) else item["name"] for item in data]

    async def complete(self, token, model, messages):
        data = await aihub.http("POST", "https://text.pollinations.ai/openai",
                                json={"model": model, "messages": messages})
        return data["choices"][0]["message"].get("content")


Pollinations(
    __name__, "Pol", "AI Pollinations", "گفتگوی رایگان Pollinations بدون ثبت نام.",
    limits="سطح ناشناس مدل‌های کمی دارد و سرعت درخواست محدود است.",
).register()
