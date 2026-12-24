"""AI Horde image generation (volunteer computers, anonymous key)."""
import asyncio

from TNTSelf.functions import aihub
from TNTSelf.plugins.ai.Horde import AUTO, horde, model_names


class HordeImage(aihub.ImageService):
    async def fetch_models(self, token):
        return await model_names("image")

    async def generate(self, event, token, model, prompt):
        payload = {"prompt": prompt, "params": {"width": 512, "height": 512, "steps": 20, "n": 1},
                   "nsfw": False, "censor_nsfw": True, "r2": True}
        if model != AUTO:
            payload["models"] = [model]
        job = (await horde("POST", "/generate/async", payload))["id"]
        shown = None
        for turn in range(150):
            await asyncio.sleep(10)
            data = await horde("GET", f"/generate/check/{job}")
            if data.get("faulted") or data.get("is_possible") is False:
                raise aihub.AIError("No Worker Is Available For This Model. Choose Another Model.")
            if data.get("done"):
                result = await horde("GET", f"/generate/status/{job}")
                if not result.get("generations"):
                    raise aihub.AIError("The Image Was Not Created.")
                content, _ = await aihub.http("GET", result["generations"][0]["img"], raw=True)
                return content
            position = data.get("queue_position")
            if turn % 3 == 0 and position != shown:
                shown = position
                await event.edit(f"**֍ {self.name} Is Waiting In The Queue**\n\n**֍ Position:** `{position}`\n**֍ Wait:** `{data.get('wait_time', 0)}` Seconds")
        await horde("DELETE", f"/generate/status/{job}")
        raise aihub.AIError("The AI Horde Queue Is Too Long. Try Again Later.")


HordeImage(
    __name__, "HordeImg", "AI Horde Image", "Image Generation On Volunteer Computers.",
    limits="The Anonymous Queue Is Sometimes Over 30 Minutes; It Is Cancelled After 25 Minutes. Images Are 512x512.",
    prefer=(AUTO,),
).register()
