"""Mistral free API tier."""
from TNTSelf.functions import aihub

aihub.ChatService(
    __name__, "Mistral", "AI Mistral", "Mistral Models.",
    base="https://api.mistral.ai/v1",
    key_url="https://console.mistral.ai/api-keys",
    key_steps=("Sign Up", "Enable The Free Plan", "Create An API Key"),
    limits="The Free Plan Has A Low Request Rate And Data May Be Used For Training.",
    prefer=("mistral-small-latest", "mistral-small", "mistral"),
).register()
