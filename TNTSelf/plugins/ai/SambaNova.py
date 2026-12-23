"""SambaNova Cloud free tier."""
from TNTSelf.functions import aihub

aihub.ChatService(
    __name__, "Samba", "AI SambaNova", "Large open-source models on SambaNova Cloud.",
    base="https://api.sambanova.ai/v1",
    key_url="https://cloud.sambanova.ai/apis",
    key_steps=("Sign up without adding a payment method to stay free", "Create an API key", "Copy the key"),
    limits="The free plan caps requests per minute and day.",
    prefer=("gpt-oss", "llama"),
).register()
