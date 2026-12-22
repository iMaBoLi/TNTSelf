"""Mistral free API tier."""
from TNTSelf.functions import aihub

aihub.ChatService(
    __name__, "Mistral", "AI Mistral", "مدل‌های Mistral.",
    base="https://api.mistral.ai/v1",
    key_url="https://console.mistral.ai/api-keys",
    key_steps=("ثبت نام کن", "پلن رایگان را فعال کن", "یک API key بساز"),
    limits="پلن رایگان سرعت درخواست پایین دارد و ممکن است داده‌ها برای آموزش استفاده شوند.",
    prefer=("mistral-small-latest", "mistral-small", "mistral"),
).register()
