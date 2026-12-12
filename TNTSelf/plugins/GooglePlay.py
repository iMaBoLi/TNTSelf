import asyncio
from google_play_scraper import app,search,exceptions
from TNTSelf import client
__NAME__="Google Play"
__INFO__={"Help":"Search Play Store apps and inspect app metadata, ratings, installs and screenshots.","Help_fa":"جستجو و بررسی اطلاعات، امتیاز، نصب و تصاویر برنامه‌های پلی‌استور.","Commands":{"{CMD}GPSearch <Name>":{"Help":"Search Google Play."},"{CMD}GPInfo <App-ID>":{"Help":"Show app details and screenshots."}}}
client.HELP.update({__NAME__:__INFO__})
@client.Command(command=r"GPSearch\s+(.+)")
async def searchapps(e):
 await e.edit(client.STRINGS["wait"]);q=e.pattern_match.group(1).strip()
 try:
  items=await asyncio.to_thread(search,q,n_hits=10)
  if not items:return await e.edit("برنامه‌ای پیدا نشد.")
  lines=[f"📱 **Google Play · {q}**",""]
  for i,x in enumerate(items,1):lines.append(f"{i}. **{x.get('title','—')}**\n`{x.get('appId','')}` · ⭐ {x.get('score','—')} · {x.get('installs','—')} نصب")
  await e.edit("\n".join(lines))
 except Exception as ex:await e.edit("جستجو ناموفق بود: "+str(ex)[:160])
@client.Command(command=r"GPInfo\s+([A-Za-z0-9_.]+)")
async def appinfo(e):
 await e.edit(client.STRINGS["wait"]);appid=e.pattern_match.group(1)
 try:
  d=await asyncio.to_thread(app,appid)
  desc=(d.get("description") or "")[:850];free="رایگان" if d.get("free") else f"{d.get('price','—')} {d.get('currency','')}"
  cap=(f"📱 **{d.get('title','—')}**\n`{appid}`\n\n⭐ {d.get('score','—')} · {d.get('ratings',0):,} امتیاز · {d.get('reviews',0):,} نظر\n"
       f"⬇️ {d.get('installs','—')} نصب · 💳 {free}\n🏷 {d.get('genre','—')} · 👨‍💻 {d.get('developer','—')}\n\n{desc}\n\n[صفحه برنامه]({d.get('url','https://play.google.com/store/apps/details?id='+appid)})")
  if d.get("icon"):await e.client.send_file(e.chat_id,d["icon"],caption=cap)
  else:await e.edit(cap)
  shots=d.get("screenshots") or []
  if shots:await e.client.send_file(e.chat_id,shots[:8],caption="🖼 تصاویر برنامه")
  await e.delete()
 except exceptions.NotFoundError:await e.edit("برنامه با این شناسه پیدا نشد.")
 except Exception as ex:await e.edit("دریافت اطلاعات ناموفق بود: "+str(ex)[:180])
