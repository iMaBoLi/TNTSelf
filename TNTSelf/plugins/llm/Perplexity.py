"""Perplexity Agent API: answers from live web search with sources."""
from TNTSelf.functions import llm

EFFORTS = ("fast", "low", "medium", "high")


class Perplexity(llm.LLMService):
    web = False  # every answer already searches the web

    async def fetch_models(self, token):
        return list(EFFORTS) + await super().fetch_models(token)

    async def model(self, db):
        return db.get_key(self.model_key) or "low"

    async def chat(self, token, model, messages, system=None, files=(), web=False):
        items = [dict(message) for message in messages]
        if files:
            items[-1]["content"] = [{"type": "input_text", "text": items[-1]["content"]},
                                    *[{"type": "input_image", "image_url": llm.data_url(mime, content)}
                                      for mime, content, _ in files]]
        items = [{"type": "message", **item} for item in items]
        if model in EFFORTS:
            body = {"effort": model, "input": items}
        else:
            body = {"model": model, "input": items, "tools": [{"type": "web_search"}]}
        if system:
            body["instructions"] = system
        data = await llm.request("POST", f"{self.base}/agent", self.headers(token), json=body, timeout=600)
        texts, sources = [], []
        for item in data.get("output") or []:
            if item.get("type") == "search_results":
                sources += [row.get("url") for row in item.get("results") or []]
            elif item.get("type") == "message":
                texts += [p.get("text", "") for p in item.get("content") or [] if p.get("type") == "output_text"]
        return "".join(texts), sources, (data.get("usage") or {}).get("total_tokens")

    def extra_commands(self):
        return {f"{self.cmd}Deep <Text>": ("To Do A Deep Research With Many Sources.",
                                           self.cmd + r"Deep(?:\s+([\s\S]+))?", self.deep_command)}

    async def deep_command(self, event):
        await self.converse(event, model="high")


Perplexity(
    __name__, "Pplx", "AI Perplexity", "Perplexity: Web Answers With Sources And Deep Research.",
    base="https://api.perplexity.ai/v1",
    key_url="https://www.perplexity.ai/account/api",
    key_steps=("Sign In To Perplexity", "Add Billing Credit", "Create And Copy An API Key"),
    limits="Paid Service, Every Request Uses Your Credit.",
).register()
