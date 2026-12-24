"""OVHcloud AI Endpoints, anonymous access."""
from TNTSelf.functions import aihub

aihub.ChatService(
    __name__, "OVH", "AI OVH", "Open-source Models On OVHcloud (GPT-OSS, Llama, Qwen, Mistral And More).",
    base="https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
    limits="Without A Key, About 2 Requests Per Minute Per Model.",
    prefer=("gpt-oss-120b", "llama-3_3", "mistral-small"),
).register()
