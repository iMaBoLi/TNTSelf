"""Z.ai (Zhipu) free Flash models."""
from TNTSelf.functions import aihub

aihub.ChatService(
    __name__, "ZAI", "AI ZAI", "مدل‌های رایگان GLM Flash شرکت Z.ai.",
    base="https://api.z.ai/api/paas/v4",
    key_url="https://z.ai/manage-apikey/apikey-list",
    key_steps=("ثبت نام کن", "یک API key بساز", "کلید را کپی کن"),
    static_models=("glm-4.7-flash", "glm-4.5-flash"),  # the models listed as Free on their pricing page
    limits="فقط همین دو مدل رایگان‌اند و درخواست همزمان محدود است.",
).register()
