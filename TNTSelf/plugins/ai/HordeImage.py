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
                raise aihub.AIError("هیچ کارگری برای این مدل نیست. مدل دیگری انتخاب کن.")
            if data.get("done"):
                result = await horde("GET", f"/generate/status/{job}")
                if not result.get("generations"):
                    raise aihub.AIError("عکس ساخته نشد.")
                content, _ = await aihub.http("GET", result["generations"][0]["img"], raw=True)
                return content
            position = data.get("queue_position")
            if turn % 3 == 0 and position != shown:
                shown = position
                await event.edit(f"{self.name}: نوبت در صف {position}، حدود {data.get('wait_time', 0)} ثانیه")
        await horde("DELETE", f"/generate/status/{job}")
        raise aihub.AIError("صف AI Horde خیلی طولانی است. بعدا امتحان کن.")


HordeImage(
    __name__, "HordeImg", "AI Horde Image", "ساخت عکس روی کامپیوترهای داوطلبان.",
    limits="صف ناشناس گاهی بیش از ۳۰ دقیقه است؛ بعد از ۲۵ دقیقه لغو می‌شود. عکس ۵۱۲ در ۵۱۲ است.",
    prefer=(AUTO,),
).register()
