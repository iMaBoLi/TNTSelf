"""Kilo gateway: free models without a key."""
from TNTSelf.functions import aihub


class Kilo(aihub.ChatService):
    async def fetch_models(self, token):
        data = await aihub.http("GET", f"{self.base}/models", timeout=40)
        return [item["id"] for item in data["data"] if item.get("isFree") and self.filter_model(item["id"])]


Kilo(
    __name__, "Kilo", "AI Kilo", "Several Free Models From The Kilo Gateway Without Registration.",
    base="https://api.kilo.ai/api/gateway",
    limits="Anonymous Requests Per Hour Are Limited. The Free Model List Changes. Texts May Be Stored To Improve Models; Do Not Send Private Information.",
    prefer=("kilo-auto/free", "openrouter/free"),
).register()
