"""Z.ai (Zhipu) free Flash models."""
from TNTSelf.functions import aihub

aihub.ChatService(
    __name__, "ZAI", "AI ZAI", "Free GLM Flash models from Z.ai.",
    base="https://api.z.ai/api/paas/v4",
    key_url="https://z.ai/manage-apikey/apikey-list",
    key_steps=("Sign up", "Create an API key", "Copy the key"),
    static_models=("glm-4.7-flash", "glm-4.5-flash"),  # the models listed as Free on their pricing page
    limits="Only these two models are free and concurrent requests are limited.",
).register()
