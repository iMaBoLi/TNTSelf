"""Kilo gateway: free models without a key."""
from TNTSelf.functions import aihub


class Kilo(aihub.ChatService):
    async def fetch_models(self, token):
        data = await aihub.http("GET", f"{self.base}/models", timeout=40)
        return [item["id"] for item in data["data"] if item.get("isFree") and self.filter_model(item["id"])]


Kilo(
    __name__, "Kilo", "AI Kilo", "چند مدل رایگان از درگاه Kilo بدون ثبت نام.",
    base="https://api.kilo.ai/api/gateway",
    limits="تعداد درخواست ناشناس در ساعت محدود است. لیست مدل‌های رایگان تغییر می‌کند. "
           "ممکن است متن‌ها برای بهبود مدل ذخیره شوند؛ اطلاعات خصوصی نفرست.",
    prefer=("kilo-auto/free", "openrouter/free"),
).register()
