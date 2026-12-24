"""AI Horde text generation (volunteer computers, anonymous key)."""
import asyncio

from TNTSelf.functions import aihub

API = "https://aihorde.net/api/v2"
HEADERS_KEY = "0000000000"  # the public anonymous key of AI Horde
AUTO = "auto"


async def horde(method, path, json=None):
    """AI Horde reads the key from its own header, not from Authorization."""
    import aiohttp
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=40),
                                         headers={"apikey": HEADERS_KEY, "Client-Agent": "TNTSelf:1:none"}) as session:
            async with session.request(method, API + path, json=json) as response:
                data = await response.json(content_type=None)
                if response.status >= 400:
                    raise aihub.AIError(f"HTTP {response.status}: {(data or {}).get('message', '')}"[:300])
                return data
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as exc:
        raise aihub.AIError(f"Could Not Connect To AI Horde ( {type(exc).__name__} )")


async def model_names(kind):
    data = await horde("GET", f"/status/models?type={kind}")
    return [AUTO] + [item["name"] for item in sorted(data, key=lambda item: -item.get("count", 0))]


class Horde(aihub.ChatService):
    async def fetch_models(self, token):
        return await model_names("text")

    async def complete(self, token, model, messages):
        prompt = "".join(("User: " if m["role"] == "user" else "Assistant: ") + m["content"] + "\n"
                         for m in messages)[-10000:] + "Assistant:"
        payload = {"prompt": prompt, "params": {"max_length": 400, "max_context_length": 4096,
                                                "stop_sequence": ["\nUser:"]}}
        if model != AUTO:
            payload["models"] = [model]
        job = (await horde("POST", "/generate/text/async", payload))["id"]
        for _ in range(120):
            await asyncio.sleep(5)
            data = await horde("GET", f"/generate/text/status/{job}")
            if data.get("faulted") or data.get("is_possible") is False:
                raise aihub.AIError("No Worker Is Available For This Model. Choose Another Model.")
            if data.get("done") and data.get("generations"):
                return data["generations"][0]["text"].split("\nUser:")[0].strip()
        await horde("DELETE", f"/generate/text/status/{job}")
        raise aihub.AIError("The AI Horde Queue Is Too Long. Try Again Later.")


Horde(
    __name__, "Horde", "AI Horde", "Models That Run On Volunteer Computers.",
    limits="There Is A Queue And It May Take Several Minutes. Answers Are Short. The Owner Of The Volunteer Computer Can See The Text; Do Not Send Private Information.",
    prefer=(AUTO,),
).register()
