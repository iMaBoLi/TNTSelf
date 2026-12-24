"""Groq free plan Whisper (uses the key of the Groq plugin)."""
from TNTSelf.functions import aihub

aihub.SttService(
    __name__, "GroqStt", "AI Groq Speech", "Speech To Text With Whisper On Groq. Shares Its Key With .Groq.",
    base="https://api.groq.com/openai/v1",
    key_url="https://console.groq.com/keys",
    key_steps=("Sign Up", "Click Create API Key", "Not Needed If You Already Registered The Groq Key"),
    limits="The Free Plan Limits Audio Minutes Per Hour And Day.",
    prefer=("turbo",), key_db="AI_KEY_Groq",
).register()
