"""Groq free plan."""
from TNTSelf.functions import aihub

aihub.ChatService(
    __name__, "Groq", "AI Groq", "Open-source Models With Very High Speed.",
    base="https://api.groq.com/openai/v1",
    key_url="https://console.groq.com/keys",
    key_steps=("Sign Up", "Click Create API Key", "Copy The Key"),
    limits="The Free Plan Limits Requests And Tokens Per Minute And Day.",
    prefer=("gpt-oss-120b", "llama-3.3", "llama"),
).register()
