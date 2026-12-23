"""Groq free plan."""
from TNTSelf.functions import aihub

aihub.ChatService(
    __name__, "Groq", "AI Groq", "Open-source models with very high speed.",
    base="https://api.groq.com/openai/v1",
    key_url="https://console.groq.com/keys",
    key_steps=("Sign up", "Click Create API Key", "Copy the key"),
    limits="The free plan limits requests and tokens per minute and day.",
    prefer=("gpt-oss-120b", "llama-3.3", "llama"),
).register()
