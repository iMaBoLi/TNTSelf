"""OVHcloud AI Endpoints image generation, anonymous access."""
import base64

from TNTSelf.functions import aihub


class OVHImage(aihub.ImageService):
    async def generate(self, event, token, model, prompt):
        data = await aihub.http("POST", f"{self.base}/images/generations", timeout=180,
                                json={"model": model, "prompt": prompt, "response_format": "b64_json"})
        return base64.b64decode(data["data"][0]["b64_json"])


OVHImage(
    __name__, "OVHImg", "AI OVH Image", "Image Generation With Stable Diffusion XL On OVHcloud.",
    base="https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
    limits="About 2 Requests Per Minute Without A Key.",
    only=lambda model: "diffusion" in model.lower(),
).register()
