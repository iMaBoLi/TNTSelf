"""Groq free plan."""
from TNTSelf.functions import aihub

aihub.ChatService(
    __name__, "Groq", "AI Groq", "مدل‌های متن‌باز با سرعت خیلی بالا.",
    base="https://api.groq.com/openai/v1",
    key_url="https://console.groq.com/keys",
    key_steps=("ثبت نام کن", "روی Create API Key بزن", "کلید را کپی کن"),
    limits="پلن رایگان محدودیت درخواست و توکن در دقیقه و روز دارد.",
    prefer=("gpt-oss-120b", "llama-3.3", "llama"),
).register()
