"""Cohere trial key through the compatibility API."""
from TNTSelf.functions import aihub


class Cohere(aihub.ChatService):
    async def fetch_models(self, token):
        data = await aihub.http("GET", "https://api.cohere.com/v1/models", token=token,
                                params={"endpoint": "chat", "page_size": 100}, timeout=40)
        return [item["name"] for item in data["models"] if self.filter_model(item["name"])]


Cohere(
    __name__, "Cohere", "AI Cohere", "مدل‌های Command شرکت Cohere.",
    base="https://api.cohere.ai/compatibility/v1",
    key_url="https://dashboard.cohere.com/api-keys",
    key_steps=("ثبت نام کن", "یک Trial key بساز", "کلید را کپی کن"),
    limits="کلید آزمایشی رایگان است ولی سقف ماهانه و دقیقه‌ای دارد و برای استفاده تجاری نیست.",
    prefer=("command-a",),
).register()
