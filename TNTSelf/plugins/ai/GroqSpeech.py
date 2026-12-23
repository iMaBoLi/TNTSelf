"""Groq free plan Whisper (uses the key of the Groq plugin)."""
from TNTSelf.functions import aihub

aihub.SttService(
    __name__, "GroqStt", "AI Groq Speech", "Speech to text with Whisper on Groq. Shares its key with .Groq.",
    base="https://api.groq.com/openai/v1",
    key_url="https://console.groq.com/keys",
    key_steps=("Sign up", "Click Create API Key", "Not needed if you already registered the Groq key"),
    limits="The free plan limits audio minutes per hour and day.",
    prefer=("turbo",), key_db="AI_KEY_Groq",
).register()
