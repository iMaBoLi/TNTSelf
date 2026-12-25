"""Anthropic Claude with your own API key."""
from TNTSelf.functions import llm


class Claude(llm.LLMService):
    accepts = ("image/", "application/pdf")

    def headers(self, token):
        return {"x-api-key": token, "anthropic-version": "2026-10-21"}

    async def chat(self, token, model, messages, system=None, files=(), web=False):
        items = [dict(message) for message in messages]
        if files:
            blocks = [{"type": "image" if mime.startswith("image/") else "document",
                       "source": {"type": "base64", "media_type": mime, "data": llm.b64(content)}}
                      for mime, content, _ in files]
            items[-1]["content"] = blocks + [{"type": "text", "text": items[-1]["content"]}]
        body = {"model": model, "max_tokens": 8000, "messages": items}
        if system:
            body["system"] = system
        if web:
            body["tools"] = [{"type": "web_search_20250305", "name": "web_search", "max_uses": 5}]
        texts, sources, used = [], [], 0
        for _ in range(4):
            data = await llm.request("POST", f"{self.base}/messages", self.headers(token), json=body)
            usage = data.get("usage") or {}
            used += usage.get("input_tokens", 0) + usage.get("output_tokens", 0)
            for block in data.get("content") or []:
                if block.get("type") == "text":
                    texts.append(block.get("text", ""))
                    sources += [note.get("url") for note in block.get("citations") or []]
            # A long web search pauses the turn; sending it back continues it.
            if data.get("stop_reason") != "pause_turn":
                break
            body["messages"] = body["messages"] + [{"role": "assistant", "content": data["content"]}]
        return "".join(texts), sources, used


Claude(
    __name__, "Claude", "AI Claude", "Anthropic Claude Models: Chat, Web Search, Photos And PDF Files.",
    base="https://api.anthropic.com/v1",
    key_url="https://platform.claude.com/settings/keys",
    key_steps=("Sign In To Claude Platform", "Add Billing Credit", "Create And Copy An API Key"),
    limits="Paid Service, Every Request Uses Your Credit.",
    prefer=("claude-sonnet-5-6", "claude-sonnet", "claude"),
).register()
