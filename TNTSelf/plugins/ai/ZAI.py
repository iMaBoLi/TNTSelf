"""Z.ai (Zhipu) free Flash models."""
from TNTSelf.functions import aihub

aihub.ChatService(
    __name__, "ZAI", "AI ZAI", "Free GLM Flash Models From Z.ai.",
    base="https://api.z.ai/api/paas/v4",
    key_url="https://z.ai/manage-apikey/apikey-list",
    key_steps=("Sign Up", "Create An API Key", "Copy The Key"),
    static_models=("glm-4.7-flash", "glm-4.5-flash"),  # the models listed as Free on their pricing page
    limits="Only These Two Models Are Free And Concurrent Requests Are Limited.",
).register()
