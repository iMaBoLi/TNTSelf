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
    "info": "**{STR} Query:** ( `{}` )\n\n**{STR} Title:** ( `{}` )\n\n`{}`\n\n**[{STR} Read More]({})**"
}

@client.Command(command="SWiki (.+)")
async def wikisearch(event):
    await event.edit(client.STRINGS["wait"])
    query = event.pattern_match.group(1).strip()
    try:
        search_results = wikipedia.search(query)
        if not search_results:
            return await event.edit(client.getstrings(STRINGS)["not"].format(query))
        for result in search_results:
            try:
                page = wikipedia.page(result)
                summary = page.summary
                if len(summary) > 3800:
                    summary = summary[:3800] + "  ....."
                text = client.getstrings(STRINGS)["info"].format(query, page.title, summary, page.url)
                return await event.edit(text=text)
            except (wikipedia.exceptions.PageError, wikipedia.exceptions.DisambiguationError):
                continue
        await event.edit(client.getstrings(STRINGS)["not"].format(query))
    except:
        await event.edit(client.getstrings(STRINGS)["not"].format(query))