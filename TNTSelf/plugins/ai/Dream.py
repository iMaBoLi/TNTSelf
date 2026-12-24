"""Dream (dream.ai) image generation with art styles, through the somnium library."""
import asyncio

from TNTSelf import client
from TNTSelf.functions import aihub


class Dream(aihub.ImageService):
    _styles = None

    async def styles(self):
        if not self._styles:
            from somnium import Somnium
            try:
                found = await asyncio.to_thread(Somnium.Styles)
            except Exception as exc:
                raise aihub.AIError(f"Could Not Get The Style List ( {type(exc).__name__} )")
            self._styles = dict(list(found.items())[:100])
        return self._styles

    async def models(self, db):
        return list(await self.styles())

    async def generate(self, event, token, model, prompt):
        from somnium import Somnium
        styles = await self.styles()
        if model not in styles:
            raise aihub.AIError(f"This Style No Longer Exists. Choose Another One From {client.CMD}DreamModels.")
        try:
            url = await asyncio.to_thread(Somnium.Generate, prompt, int(styles[model]))
        except Exception as exc:
            raise aihub.AIError(f"Dream Did Not Respond ( {type(exc).__name__} )")
        if not url:
            raise aihub.AIError("The Image Was Not Created. Try Again Or Change The Style.")
        content, _ = await aihub.http("GET", url, raw=True)
        return content


service = Dream(
    __name__, "Dream", "AI Dream", "Image Generation With Dream Art Styles. Every \"Model\" Is A Style.",
    limits="This Is An Unofficial Service And May Sometimes Be Unavailable.",
    model_key="STYLE_IMAGE",  # the style saved by the old plugin keeps working
).register()

# Command names of the old AiImage plugin.
service.command(r"GenPhoto(?:\s+([\s\S]+))?", service.draw_command)
service.command(r"SStyle(?:\s+(.+))?", service.model_command)
