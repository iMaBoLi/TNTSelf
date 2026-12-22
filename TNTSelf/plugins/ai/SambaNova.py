"""SambaNova Cloud free tier."""
from TNTSelf.functions import aihub

aihub.ChatService(
    __name__, "Samba", "AI SambaNova", "مدل‌های متن‌باز بزرگ روی SambaNova Cloud.",
    base="https://api.sambanova.ai/v1",
    key_url="https://cloud.sambanova.ai/apis",
    key_steps=("ثبت نام کن و روش پرداخت اضافه نکن تا رایگان بماند", "یک API key بساز", "کلید را کپی کن"),
    limits="پلن رایگان سقف درخواست در دقیقه و روز دارد.",
    prefer=("gpt-oss", "llama"),
).register()
