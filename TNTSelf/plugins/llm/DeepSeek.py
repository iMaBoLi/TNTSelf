"""DeepSeek with your own API key."""
from TNTSelf.functions import aihub, llm


class DeepSeek(llm.LLMService):
    web = False
    think = True

    async def chat(self, token, model, messages, system=None, files=(), web=False):
        items = [dict(message) for message in messages]
        if files:
            items[-1]["content"] = [{"type": "text", "text": items[-1]["content"]},
                                    *[{"type": "image_url", "image_url": {"url": llm.data_url(mime, content)}}
                                      for mime, content, _ in files]]
        if system:
            items.insert(0, {"role": "system", "content": system})
        data = await llm.request("POST", f"{self.base}/chat/completions", self.headers(token), json={
            "model": model, "messages": items, "thinking": {"type": "enabled" if self.think else "disabled"}})
        answer = ((data.get("choices") or [{}])[0].get("message") or {}).get("content")
        return answer, [], (data.get("usage") or {}).get("total_tokens")

    async def run(self, db, messages, system=None, files=(), web=False):
        self.think = db.get_key("AI_THINK_DeepSeek") != "off"
        return await super().run(db, messages, system=system, files=files)

    def extra_commands(self):
        return {
            f"{self.cmd}Think <On-Off>": ("To Turn On-Off Deep Thinking.",
                                          self.cmd + r"Think(?:\s+(On|Off))?", self.think_command),
            f"{self.cmd}Balance": ("To Get The Account Balance.", self.cmd + "Balance", self.balance_command),
        }

    async def think_command(self, event):
        db, value = event.client.DB, (event.pattern_match.group(1) or "").lower()
        if value:
            db.set_key("AI_THINK_DeepSeek", value)
        await aihub.show(event, f"{self.name}\n֍ Deep Thinking: {(db.get_key('AI_THINK_DeepSeek') or 'on').title()}")

    async def balance_command(self, event):
        async def work():
            data = await llm.request("GET", f"{self.base}/user/balance",
                                     self.headers(self.token(event.client.DB)), timeout=40)
            rows = [f"֍ {row.get('currency')}: {row.get('total_balance')}" for row in data.get("balance_infos", [])]
            await aihub.show(event, "DeepSeek Balance\n" + ("\n".join(rows) or "-"))

        await event.edit("**֍ Please Wait . . .**")
        aihub.spawn(event, work())


DeepSeek(
    __name__, "DeepSeek", "AI DeepSeek", "DeepSeek Models: Chat With Deep Thinking And Photos.",
    base="https://api.deepseek.com",
    key_url="https://platform.deepseek.com/api_keys",
    key_steps=("Sign In To DeepSeek Platform", "Add Billing Credit", "Create And Copy An API Key"),
    limits="Paid Service, Every Request Uses Your Credit.",
    prefer=("deepseek-flash", "deepseek"),
).register()
