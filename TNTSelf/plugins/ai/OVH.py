"""OVHcloud AI Endpoints, anonymous access."""
from TNTSelf.functions import aihub

aihub.ChatService(
    __name__, "OVH", "AI OVH", "مدل‌های متن‌باز روی OVHcloud (GPT-OSS، Llama، Qwen، Mistral و ...).",
    base="https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
    limits="بدون کلید حدود ۲ درخواست در دقیقه برای هر مدل.",
    prefer=("gpt-oss-120b", "llama-3_3", "mistral-small"),
).register()
