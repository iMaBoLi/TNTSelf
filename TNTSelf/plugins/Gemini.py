import asyncio,html,os
from google import genai
from TNTSelf import client

__NAME__="Gemini"
__INFO__={"Help":"Chat with Gemini, manage your API key, reset context and export chat history.","Commands":{"{CMD}SetGeminiKey <Key>":{"Help":"Save Gemini API key."},"{CMD}Gemini <Text>":{"Help":"Ask Gemini a question."},"{CMD}ClearGemini":{"Help":"Clear the current conversation."},"{CMD}ExportGemini":{"Help":"Export conversation as HTML."}}}
client.HELP.update({__NAME__:__INFO__})
_SESSIONS={}
_LOCKS={}

def _state(event):
    key=id(event.client)
    if key not in _SESSIONS:_SESSIONS[key]=[]
    if key not in _LOCKS:_LOCKS[key]=asyncio.Lock()
    return _SESSIONS[key],_LOCKS[key]

@client.Command(command=r"SetGeminiKey\s+(\S+)")
async def setkey(event):
    key=event.pattern_match.group(1).strip()
    if len(key)<20:return await event.edit("The API key does not look valid.", parse_mode="")
    event.client.DB.set_key("GEMINI_APIKEY",key)
    await event.edit("✅ Gemini key saved. For safety the key is never shown in messages.")
    # The command message contains the key: remove it from the chat.
    try:
        await event.client.delete_messages(event.chat_id, event.id)
    except Exception:
        pass

@client.Command(command=r"Gemini\s+([\s\S]+)")
async def chat(event):
    prompt=event.pattern_match.group(1).strip()
    if not prompt:return await event.edit("Enter your question.")
    key=event.client.DB.get_key("GEMINI_APIKEY")
    if not key:return await event.edit("Set your key first with SetGeminiKey.")
    await event.edit(client.STRINGS["wait"])
    history,lock=_state(event)
    async with lock:
        try:
            def ask():
                c=genai.Client(api_key=key)
                contents=[{"role":r,"parts":[{"text":t}]} for r,t in history[-20:]]
                contents.append({"role":"user","parts":[{"text":prompt}]})
                return c.models.generate_content(model="gemini-2.5-flash",contents=contents).text
            answer=await asyncio.to_thread(ask)
            if not answer:raise RuntimeError("Empty response received from the service")
            history.extend([("user",prompt),("model",answer)])
            del history[:-40]
            await event.edit(("✨ GEMINI\n\n"+answer)[:4000],parse_mode="")
        except Exception as exc:await event.edit("Gemini request failed: "+str(exc)[:220],parse_mode="")

@client.Command(command="ClearGemini")
async def clear(event):
    history,_=_state(event);history.clear()
    await event.edit("🧹 Gemini chat history cleared.")

@client.Command(command="ExportGemini")
async def export(event):
    history,_=_state(event)
    if not history:return await event.edit("There is no history to export.")
    path=os.path.join(event.client.PATH,"Gemini-Chat.html")
    try:
        body="".join(f'<article class="{r}"><b>{html.escape(r)}</b><p>{html.escape(t).replace(chr(10),"<br>")}</p></article>' for r,t in history)
        page='<!doctype html><html><meta charset="utf-8"><title>Gemini Chat</title><style>body{background:#111827;color:#eee;font:16px sans-serif;max-width:850px;margin:40px auto;padding:0 16px}article{padding:16px;margin:12px 0;border-radius:14px;background:#263244}article.user{background:#174b43}p{white-space:pre-wrap;overflow-wrap:anywhere}</style><h1>Gemini Chat</h1>'+body+'</html>'
        with open(path,"w",encoding="utf-8") as f:f.write(page)
        await event.client.send_file(event.chat_id,path,caption="📄 Gemini chat history")
        await event.delete()
    except Exception as exc:await event.edit("Export failed: "+str(exc)[:160])
    finally:
        if os.path.exists(path):os.remove(path)
