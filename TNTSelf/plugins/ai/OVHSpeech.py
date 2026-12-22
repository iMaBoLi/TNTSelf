"""OVHcloud AI Endpoints Whisper, anonymous access."""
from TNTSelf.functions import aihub

aihub.SttService(
    __name__, "OVHStt", "AI OVH Speech", "تبدیل ویس و صدا به متن با Whisper.",
    base="https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
    limits="بدون کلید حدود ۲ درخواست در دقیقه.",
    prefer=("turbo",),
).register()
