"""OVHcloud AI Endpoints, anonymous access."""
from TNTSelf.functions import aihub

aihub.ChatService(
    __name__, "OVH", "AI OVH", "Open-source models on OVHcloud (GPT-OSS, Llama, Qwen, Mistral and more).",
    base="https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
    limits="Without a key, about 2 requests per minute per model.",
    prefer=("gpt-oss-120b", "llama-3_3", "mistral-small"),
).register()
