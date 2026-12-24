"""Pollinations anonymous image API."""
import random

from TNTSelf.functions import aihub


class PollinationsImage(aihub.ImageService):
    async def fetch_models(self, token):
        return await aihub.http("GET", "https://image.pollinations.ai/models", timeout=40)

    async def generate(self, event, token, model, prompt):
        content, _ = await aihub.http(
            "GET", "https://image.pollinations.ai/prompt/" + aihub.url_quote(prompt[:1500]),
            params={"model": model, "width": 1024, "height": 1024, "nologo": "true",
                    "seed": random.randint(1, 10 ** 9)}, raw=True, timeout=180)
        return content


PollinationsImage(
    __name__, "PolImg", "AI Pollinations Image", "Free Pollinations Image Generation Without Registration.",
    limits="The Anonymous Request Rate Is Limited.",
).register()
