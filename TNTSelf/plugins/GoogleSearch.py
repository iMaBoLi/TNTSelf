import asyncio
from googlesearch import search as GSearch
from TNTSelf import client
__NAME__="Google Search"
__INFO__={"Help":"Search the web and return clickable results with concise descriptions.","Commands":{"{CMD}SGoogle <Text>":{"Help":"Search Google for a query."}}}
client.HELP.update({__NAME__:__INFO__})
def _search(q):
 return [{"title":x.title or x.url,"url":x.url,"description":x.description or ""} for x in GSearch(q,advanced=True,num_results=8,sleep_interval=1)]
@client.Command(command=r"SGoogle\s+(.+)",limitCmd=8)
async def google(e):
 q=e.pattern_match.group(1).strip();await e.edit(client.STRINGS["wait"])
 try:
  results=await asyncio.to_thread(_search,q)
  if not results:return await e.edit("No results found.")
  lines=["🔎 **GOOGLE SEARCH**",""]
  for i,x in enumerate(results,1):
   lines.append(f"{i}. [{x['title']}]({x['url']})")
   if x["description"]:lines.append(x["description"].replace("\n"," ")[:220])
   lines.append("")
  await e.edit("\n".join(lines)[:3900],link_preview=False)
 except Exception as ex:await e.edit(("Search failed: ")+str(ex)[:160])
