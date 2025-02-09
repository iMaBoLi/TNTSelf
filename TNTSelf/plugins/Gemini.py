from TNTSelf import client
from google import genai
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
    "getgem": "**{STR} Geeting Gemini Result For Question** ( `{}` ) **...**",
    "invkeygem": "**{STR} The Gemini ApiKey Is Invalid!**",
    "ergem": "**{STR} The Gemini Result Not Received!**\n\n`{}`",
    "resgem": "**{STR} Question** ( `{}` ):\n\n**Gemini:**",
    "getim": "**{STR} Geeting Gemini Photo For Query** ( `{}` ) **...**",
    "erim": "**{STR} The Gemini Photo Not Created!**\n\n`{}`",
    "caption": "**{STR} The Gemini Photo For Query** ( `{}` ) **Created!**"
}

@client.Command(command="SetGeminiKey (.*)")
async def savegeminiapi(event):
    await event.edit(client.STRINGS["wait"])
    api = event.pattern_match.group(1)
    client.DB.set_key("GEMINI_APIKEY", api)
    await event.edit(client.getstrings(STRINGS)["setapi"].format(api))
    
@client.Command(command="GemText (.*)")
async def geminichat(event):
    await event.edit(client.STRINGS["wait"])
    query = event.pattern_match.group(1)
    apikey = client.DB.get_key("GEMINI_APIKEY")
    if not apikey:
        return await event.edit(client.getstrings(STRINGS)["noapi"])
    await event.edit(client.getstrings(STRINGS)["getgem"].format(query))
    try:
        geminiclient = genai.Client(api_key=apikey)
        response = await geminiclient.aio.models.generate_content(
            model="gemini-2.0-flash", 
            contents=query,
        )
        result = response.text
    except Exception as error:
        if "API key not valid. Please pass a valid API key." in error:
            return await event.edit(client.getstrings(STRINGS)["invkeygem"])
        else:
            return await event.edit(client.getstrings(STRINGS)["ergem"].format(error))
    text = client.getstrings(STRINGS)["resgem"].format(query)
    await event.edit(text)
    result = result if len(result) <= 4000 else result[:4000] + "  ...."
    await event.reply(result)
    
@client.Command(command="GemPhoto (.*)")
async def geminiphoto(event):
    await event.edit(client.STRINGS["wait"])
    event.client.loop.create_task(genimgaes(event))
    
async def genimgaes(event):
    query = event.pattern_match.group(1)
    apikey = client.DB.get_key("GEMINI_APIKEY")
    if not apikey:
        return await event.edit(client.getstrings(STRINGS)["noapi"])
    await event.edit(client.getstrings(STRINGS)["getim"].format(query))
    try:
        geminiclient = genai.Client(api_key=apikey)
        gen_images = await geminiclient.aio.models.generate_images(
            model="imagen-3.0-generate-001",
            prompt=query,
            config=genai.types.GenerateImageConfig(
                number_of_images=3,
                safety_filter_level="BLOCK_ONLY_HIGH",
                person_generation="ALLOW_ADULT",
                aspect_ratio="3:4",
                negative_prompt="Outside",
            ) 
        )
    except Exception as error:
        if "API key not valid. Please pass a valid API key." in error:
            return await event.edit(client.getstrings(STRINGS)["invkeygem"])
        else:
            return await event.edit(client.getstrings(STRINGS)["ergem"].format(error))
    files = []
    for i, image in enumerate(gen_images.generated_images):
        filename = query[:10] + "-" + str(i) + ".jpg"
        with open(filename, "wb") as f:
            f.write(image.image.image_bytes)
        files.append(filename)
    caption = client.getstrings(STRINGS)["caption"].format(query)
    await client.send_file(event.chat_id, files, caption=caption)
    await event.delete()