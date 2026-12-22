"""mlvoca.com free Ollama style API."""
from TNTSelf.functions import aihub


class Mlvoca(aihub.ChatService):
    async def complete(self, token, model, messages):
        prompt = "".join(("User: " if m["role"] == "user" else "Assistant: ") + m["content"] + "\n"
                         for m in messages)[-4000:] + "Assistant:"
        data = await aihub.http("POST", "https://mlvoca.com/api/generate", timeout=240,
                                json={"model": model, "prompt": prompt, "stream": False})
        return data.get("response")


Mlvoca(
    __name__, "Mlv", "AI Mlvoca", "دو مدل کوچک رایگان بدون ثبت نام.",
    static_models=("deepseek-r1:1.5b", "tinyllama"),
    limits="مدل‌ها خیلی کوچک‌اند؛ برای متن انگلیسی ساده مناسب است و فارسی ضعیف است.",
).register()
