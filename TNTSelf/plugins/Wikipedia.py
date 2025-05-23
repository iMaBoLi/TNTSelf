from TNTSelf import client
import wikipedia

__NAME__ = "Wikipedia"
__INFO__ = {
    "Help": "To Search A Note On Wikipedia!",
    "Commands": {
        "{CMD}SWiki <Text>": {
            "Help": "To Search On Wikipedia",
            "Input": {
                "<Text>": "Text For Search"
            }
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "not": "**{STR} The Wikipedia For** ( `{}` ) **Is Not Found!**",
    "info": "**{STR} Query:** ( `{}` )\n\n**{STR} Title:** ( `{}` )\n\n`{}`"
}

@client.Command(command="SWiki (.*)")
async def wikisearch(event):
    await event.edit(client.STRINGS["wait"])
    query = event.pattern_match.group(1)
    search = wikipedia.search(query)
    if not search:
        return await event.edit(client.getstrings(STRINGS)["not"].format(query))
    page = wikipedia.page(search[0])
    result = page.summary
    if not result:
        return await event.edit(client.getstrings(STRINGS)["not"].format(query))
    if len(result) > 3800:
        result = result[:3800] + "  ....."
    text = client.getstrings(STRINGS)["info"].format(query, search, result)
    await event.edit(text=text)