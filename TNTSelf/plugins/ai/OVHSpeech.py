"""OVHcloud AI Endpoints Whisper, anonymous access."""
from TNTSelf.functions import aihub

aihub.SttService(
    __name__, "OVHStt", "AI OVH Speech", "Speech And Audio To Text With Whisper.",
    base="https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
    limits="About 2 Requests Per Minute Without A Key.",
    prefer=("turbo",),
).register()
