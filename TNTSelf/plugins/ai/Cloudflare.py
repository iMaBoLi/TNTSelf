"""Cloudflare Workers AI chat (free daily allocation)."""
from TNTSelf.functions import aihub

API = "https://api.cloudflare.com/client/v4/accounts"
KEY_STEPS = ("Open The Cloudflare Dashboard And Go To Workers AI",
             "Click Use REST API And Create A Workers AI API Token",
             "Copy The Account ID And Token")


async def model_names(account, task):
    data = await aihub.http("GET", f"{API}/{account[0]}/ai/models/search", token=account[1],
                            params={"task": task, "per_page": 100}, timeout=40)
    return [item["name"] for item in data["result"]]


class Cloudflare(aihub.ChatService):
    async def fetch_models(self, token):
        return [name for name in await model_names(token, "Text Generation") if self.filter_model(name)]

    async def complete(self, token, model, messages):
        data = await aihub.http("POST", f"{API}/{token[0]}/ai/v1/chat/completions", token=token[1],
                                json={"model": model, "messages": messages, "max_tokens": 2048}, timeout=180)
        return data["choices"][0]["message"].get("content")


Cloudflare(
    __name__, "CF", "AI Cloudflare", "Cloudflare Workers AI Models.",
    key_url="https://dash.cloudflare.com/?to=/:account/ai/workers-ai", key_steps=KEY_STEPS,
    key_parts=("AccountID", "Token"),
    limits="10,000 Free Neurons Per Day (Shared With .CFImg).",
    prefer=("llama-3.3", "gpt-oss", "llama"),
).register()
