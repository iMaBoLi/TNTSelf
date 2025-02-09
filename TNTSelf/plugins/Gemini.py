from TNTSelf import client
from google import gengemini
import requests

__INFO__ = {
    "Category": "Tools",
    "Name": "Gemini",
    "Info": {
        "Help": "To Use From Google Gemini For Chat And Create Photo!",
        "Commands": {
            "{CMD}SetGeminiKey <Key>": "Set Google Gemini Api Key",
            "{CMD}GemText <Text>": "To Get Response For Text",
            "{CMD}GemPhoto <Text>": "To Create Photo For Text",
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "setapi": "**{STR} The Gemini ApiKey** ( `{}` ) **Has Been Saved!**",
    "noapi": "**{STR} The Gemini ApiKey Is Not Saved!**",
    "getch": "**{STR} Geeting Gemini Result For Question** ( `{}` ) **...**",
    "erch": "**{STR} The Gemini Result Not Received!**\n\n`{}`",
    "result": "**{STR} Question** ( `{}` ):\n\n**Gemini:** ( `{}` )",
    "getim": "**{STR} Geeting Gemini Photo For Query** ( `{}` ) **...**",
    "erim": "**{STR} The Gemini Photo Not Created!**\n\n`{}`",
    "caption": "**{STR} The Gemini Photo For Query** ( `{}` ) **Created!**"
}

@client.Command(command="SetGeminiKey (.*)")
async def savegeminiapi(event):
    await event.edit(client.STRINGS["wgeminit"])
    api = event.pattern_match.group(1)
    client.DB.set_key("GEMINI_APIKEY", api)
    await event.edit(client.getstrings(STRINGS)["setapi"].format(api))

CONVERSATIONS = {}

async def gpt_response(query, chat_id):
    apikey = client.DB.get_key("GEMINI_APIKEY")
    client = genai.Client(api_key=apikey)
    global CONVERSATIONS
    messages = CONVERSATIONS.get(chat_id, [])
    messages.append({"role": "User", "content": query})
    response = await client.aio.models.generate_content(
        model="gemini-2.0-flash", 
        contents=query,
    )
    result = response.text
    messages.append({"role": "Gemini", "content": result})
    CONVERSATIONS[chat_id] = messages
    return result
    
@client.Command(command="GemText (.*)")
async def geminichat(event):
    await event.edit(client.STRINGS["wgeminit"])
    query = event.pattern_match.group(1)
    apikey = client.DB.get_key("GEMINI_APIKEY")
    if not apikey:
        return await event.edit(client.getstrings(STRINGS)["noapi"])
    await event.edit(client.getstrings(STRINGS)["getch"].format(query))
    try:
        result = await gpt_response(query, event.chat_id)
    except Exception as error:
        return await event.edit(client.getstrings(STRINGS)["erch"].format(error))
    text = client.getstrings(STRINGS)["result"].format(query, result)
    await event.respond(text)
    await event.delete()
    
@client.Command(command="geminiPhoto (.*)")
async def geminiphoto(event):
    await event.edit(client.STRINGS["wgeminit"])
    query = event.pattern_match.group(1)
    if not client.DB.get_key("GEMINI_APIKEY"):
        return await event.edit(client.getstrings(STRINGS)["noapi"])
    if not opengemini.api_key:
        opengemini.api_key = client.DB.get_key("GEMINI_APIKEY")
    await event.edit(client.getstrings(STRINGS)["getim"].format(query))
    try:
        result = await opengemini.Image.acreate(prompt=query, n=3, size="1024x1024")
    except Exception as error:
        return await event.edit(client.getstrings(STRINGS)["erim"].format(error))
    files = []
    for i, media in enumerate(result["data"], 1):
        filename = query + "-" + str(i) + ".jpg"
        with open(filename, "wb") as f:
            f.write(requests.get(media["url"]).content)
        files.append(filename)
    caption = client.getstrings(STRINGS)["caption"].format(query)
    await client.send_file(event.chat_id, files, caption=caption)
    await event.delete()