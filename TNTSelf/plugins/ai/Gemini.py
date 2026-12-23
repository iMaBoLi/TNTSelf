"""Google Gemini (free tier) through its OpenAI compatible API."""
from TNTSelf import client
from TNTSelf.functions import aihub
from TNTSelf.plugins.ai.AiHub import export_chat


def _is_chat(model):
    name = model.lower()
    return name.startswith(("gemini", "gemma")) and not any(
        word in name for word in ("image", "tts", "live", "embed", "audio", "robotics", "computer"))


class Gemini(aihub.ChatService):
    async def fetch_models(self, token):
        data = await aihub.http("GET", f"{self.base}/models", token=token, timeout=40)
        names = [item["id"].removeprefix("models/") for item in data.get("data", [])]
        return [name for name in names if self.filter_model(name)]


service = Gemini(
    __name__, "Gemini", "Gemini", "Google Gemini and Gemma models with free quota.",
    base="https://generativelanguage.googleapis.com/v1beta/openai",
    key_url="https://aistudio.google.com/apikey",
    key_steps=("Sign in with a Google account", "Click Create API key", "Copy the key"),
    limits="Free requests per minute and day are limited.",
    prefer=("gemini-3.5-flash-lite", "gemini-3.8-flash", "flash"), only=_is_chat,
    key_db="GEMINI_APIKEY",  # keys saved by the old plugin keep working
).register()


# Command names of the old plugin.
service.command(r"SetGeminiKey\s+(\S+)", service.set_key)


@client.Command(command="ClearGemini")
async def clear_gemini(event):
    aihub.new_chat(event.client.DB)
    await aihub.show(event, "New chat started.")


@client.Command(command="ExportGemini")
async def export_gemini(event):
    await export_chat(event)
