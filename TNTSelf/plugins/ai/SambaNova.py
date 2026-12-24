"""SambaNova Cloud free tier."""
from TNTSelf.functions import aihub

aihub.ChatService(
    __name__, "Samba", "AI SambaNova", "Large Open-source Models On SambaNova Cloud.",
    base="https://api.sambanova.ai/v1",
    key_url="https://cloud.sambanova.ai/apis",
    key_steps=("Sign Up Without Adding A Payment Method To Stay Free", "Create An API Key", "Copy The Key"),
    limits="The Free Plan Caps Requests Per Minute And Day.",
    prefer=("gpt-oss", "llama"),
).register()
