import asyncio,requests
from bs4 import BeautifulSoup
from TNTSelf import client
__NAME__="Gold Price"
__INFO__={"Help":"Fetch gold and coin market prices from TGJU.","Help_fa":"دریافت قیمت طلا و سکه از TGJU.","Commands":{"{CMD}SGold":{"Help":"Show current market quotes.","Help_fa":"نمایش نرخ‌های بازار."}}}
client.HELP.update({__NAME__:__INFO__})
def _fetch():
 r=requests.get("https://www.tgju.org/gold-chart",headers={"User-Agent":"Mozilla/5.0"},timeout=18);r.raise_for_status()
 soup=BeautifulSoup(r.text,"html.parser");out=[]
 for tr in soup.select("tr[data-market-nameslug]"):
  n=tr.find("th");p=tr.select_one("td.nf")
  if not n or not p:continue
  digits="".join(c for c in p.get_text(strip=True) if c.isdigit())
  if digits:out.append((n.get_text(" ",strip=True),int(digits)))
 return out
@client.Command(command="SGold",limitCmd=5)
async def gold(event):
 await event.edit(client.STRINGS["wait"])
 try:
  rows=await asyncio.to_thread(_fetch)
  if not rows:return await event.edit("قیمت‌ها از منبع دریافت نشدند.")
  text="🪙 **قیمت طلا و سکه · TGJU**\nواحد: ریال\n\n"+"\n".join(f"• **{n}**: `{v:,}`" for n,v in rows[:20])
  await event.edit(text+"\n\n[منبع و جزئیات](https://www.tgju.org/gold-chart)",link_preview=False)
 except Exception as e:await event.edit("دریافت قیمت ناموفق بود: "+str(e)[:180])
