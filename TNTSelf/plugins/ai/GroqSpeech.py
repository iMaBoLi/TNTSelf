"""Groq free plan Whisper (uses the key of the Groq plugin)."""
from TNTSelf.functions import aihub

aihub.SttService(
    __name__, "GroqStt", "AI Groq Speech", "تبدیل ویس به متن با Whisper روی Groq. کلید آن با .Groq مشترک است.",
    base="https://api.groq.com/openai/v1",
    key_url="https://console.groq.com/keys",
    key_steps=("ثبت نام کن", "روی Create API Key بزن", "اگر کلید Groq را قبلا ثبت کرده‌ای لازم نیست"),
    limits="پلن رایگان محدودیت دقیقه صدا در ساعت و روز دارد.",
    prefer=("turbo",), key_db="AI_KEY_Groq",
).register()
