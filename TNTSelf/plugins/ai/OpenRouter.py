"""OpenRouter: only the models that cost nothing."""
from TNTSelf.functions import aihub


class OpenRouter(aihub.ChatService):
    async def fetch_models(self, token):
        data = await aihub.http("GET", f"{self.base}/models", token=token, timeout=40)
        return [item["id"] for item in data["data"]
                if str(item.get("pricing", {}).get("prompt")) == "0"
                and str(item.get("pricing", {}).get("completion")) == "0"
                and self.filter_model(item["id"])]


OpenRouter(
    __name__, "ORouter", "AI OpenRouter", "Dozens Of Providers Behind One Gateway; Only Free Models Are Shown.",
    base="https://openrouter.ai/api/v1",
    key_url="https://openrouter.ai/settings/keys",
    key_steps=("Sign Up", "Click Create Key", "Copy The Key"),
    limits="Free Models Have A Daily Request Cap.",
    prefer=("openrouter/free",),
).register()
