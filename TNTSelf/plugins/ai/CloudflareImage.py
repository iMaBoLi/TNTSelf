"""Cloudflare Workers AI image generation (uses the key of the Cloudflare plugin)."""
import base64
import json

from TNTSelf.functions import aihub
from TNTSelf.plugins.ai.Cloudflare import API, KEY_STEPS, model_names


class CloudflareImage(aihub.ImageService):
    async def fetch_models(self, token):
        return await model_names(token, "Text-to-Image")

    async def generate(self, event, token, model, prompt):
        content, kind = await aihub.http("POST", f"{API}/{token[0]}/ai/run/{model}", token=token[1],
                                         json={"prompt": prompt[:2000]}, raw=True, timeout=180)
        if kind != "application/json":
            return content
        return base64.b64decode(json.loads(content)["result"]["image"])


CloudflareImage(
    __name__, "CFImg", "AI Cloudflare Image", "Image Generation With Workers AI. It Shares The Key With .CF.",
    key_url="https://dash.cloudflare.com/?to=/:account/ai/workers-ai", key_steps=KEY_STEPS,
    key_parts=("AccountID", "Token"), key_db="AI_KEY_CF",
    limits="10,000 Free Neurons Per Day (Shared With .CF). Some Models Need An Input Image And Do Not Work.",
    prefer=("flux-1-schnell", "flux"),
).register()
