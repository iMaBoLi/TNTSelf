"""Cohere trial key through the compatibility API."""
from TNTSelf.functions import aihub


class Cohere(aihub.ChatService):
    async def fetch_models(self, token):
        data = await aihub.http("GET", "https://api.cohere.com/v1/models", token=token,
                                params={"endpoint": "chat", "page_size": 100}, timeout=40)
        return [item["name"] for item in data["models"] if self.filter_model(item["name"])]


Cohere(
    __name__, "Cohere", "AI Cohere", "Command Models By Cohere.",
    base="https://api.cohere.ai/compatibility/v1",
    key_url="https://dashboard.cohere.com/api-keys",
    key_steps=("Sign Up", "Create A Trial Key", "Copy The Key"),
    limits="The Trial Key Is Free But Has Monthly And Per Minute Limits And Is Not For Commercial Use.",
    prefer=("command-a",),
).register()
