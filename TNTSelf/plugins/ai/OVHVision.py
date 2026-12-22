"""OVHcloud AI Endpoints vision models, anonymous access."""
from TNTSelf.functions import aihub

aihub.VisionService(
    __name__, "OVHSee", "AI OVH Vision", "توضیح عکس و جواب سوال درباره آن.",
    base="https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
    limits="بدون کلید حدود ۲ درخواست در دقیقه.",
    prefer=("qwen2.5-vl", "qwen3.6-27b"),
    only=lambda model: any(word in model.lower() for word in ("-vl", "qwen3.6", "qwen3.5")),
).register()
