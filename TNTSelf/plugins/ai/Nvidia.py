"""NVIDIA NIM API (free for Developer Program members)."""
from TNTSelf.functions import aihub

aihub.ChatService(
    __name__, "Nvidia", "AI Nvidia", "Many Models On NVIDIA Servers.",
    base="https://integrate.api.nvidia.com/v1",
    key_url="https://build.nvidia.com/settings/api-keys",
    key_steps=("Sign Up For The Free NVIDIA Developer Program", "Press Generate API Key", "Copy The Key"),
    limits="Free For Testing With A Limited Request Rate. Some Listed Models Do Not Support Chat.",
    prefer=("gpt-oss", "llama-3.3", "llama"),
).register()
