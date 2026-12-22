"""NVIDIA NIM API (free for Developer Program members)."""
from TNTSelf.functions import aihub

aihub.ChatService(
    __name__, "Nvidia", "AI Nvidia", "مدل‌های زیاد روی سرورهای NVIDIA.",
    base="https://integrate.api.nvidia.com/v1",
    key_url="https://build.nvidia.com/settings/api-keys",
    key_steps=("در NVIDIA Developer Program رایگان ثبت نام کن", "روی Generate API Key بزن", "کلید را کپی کن"),
    limits="برای آزمایش رایگان است و سرعت درخواست محدود است. بعضی مدل‌های لیست گفتگو را پشتیبانی نمی‌کنند.",
    prefer=("gpt-oss", "llama-3.3", "llama"),
).register()
