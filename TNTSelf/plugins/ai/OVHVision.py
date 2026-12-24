"""OVHcloud AI Endpoints vision models, anonymous access."""
from TNTSelf.functions import aihub

aihub.VisionService(
    __name__, "OVHSee", "AI OVH Vision", "Describe A Photo And Answer Questions About It.",
    base="https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
    limits="About 2 Requests Per Minute Without A Key.",
    prefer=("qwen2.5-vl", "qwen3.6-27b"),
    only=lambda model: any(word in model.lower() for word in ("-vl", "qwen3.6", "qwen3.5")),
).register()
