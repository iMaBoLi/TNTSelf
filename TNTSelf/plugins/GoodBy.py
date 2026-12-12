from telethon import events
from TNTSelf import client
from .Variebels import add_items
__NAME__="GoodBy"
__INFO__={"Help":"Configure per-chat goodbye templates with dynamic placeholders.","Help_fa":"تنظیم پیام خداحافظی گروه با متغیرهای پویا.","Commands":{"{CMD}Goodby <On-Off>":{"Help":"Enable or disable automatic goodbye."},"{CMD}SetGoodby":{"Help":"Save replied message or media as template.","Reply":["Message","Media"]},"{CMD}DelGoodby":{"Help":"Remove this chat template."},"{CMD}GetGoodby":{"Help":"Preview saved template."},"{CMD}GoodByList":{"Help":"List configured chats."},"{CMD}CleanGoodbyList":{"Help":"Remove all templates."}}}
client.HELP.update({__NAME__:__INFO__})
@client.Command(command=r"Goodby\s+(On|Off)")
async def mode(e):
 v=e.pattern_match.group(1).upper();e.client.DB.set_key("GOODBY_MODE",v);await e.edit("👋 خداحافظی خودکار: **"+("فعال" if v=="ON" else "غیرفعال")+"**")
@client.Command(command="SetGoodby")
async def setmsg(e):
 if not e.is_group:return await e.edit(client.STRINGS["only"]["Group"])
 if not e.reply_message:return await e.edit("روی پیام یا رسانه موردنظر ریپلای کن.")
 saved=await e.reply_message.save();d=e.client.DB.get_key("GOODBY_CHATS") or {};d[str(e.chat_id)]=saved;e.client.DB.set_key("GOODBY_CHATS",d);await e.edit("✅ قالب خداحافظی ذخیره شد.")
@client.Command(command="DelGoodby")
async def delete(e):
 d=e.client.DB.get_key("GOODBY_CHATS") or {};old=d.pop(str(e.chat_id),d.pop(e.chat_id,None))
 if old is None:return await e.edit("قالبی ذخیره نشده است.")
 e.client.DB.set_key("GOODBY_CHATS",d);await e.edit("🗑 قالب حذف شد.")
@client.Command(command="GetGoodby")
async def preview(e):
 d=e.client.DB.get_key("GOODBY_CHATS") or {};x=d.get(str(e.chat_id),d.get(e.chat_id))
 if not x:return await e.edit("قالبی ذخیره نشده است.")
 try:
  m=await e.client.get_messages(int(x["chat_id"]),ids=int(x["msg_id"]))
  if not m:return await e.edit("پیام قالب دیگر در دسترس نیست.")
  await e.client.send_message(e.chat_id,m);await e.delete()
 except Exception as ex:await e.edit("پیش‌نمایش ناموفق: "+str(ex)[:140])
@client.Command(command="GoodByList")
async def listing(e):
 d=e.client.DB.get_key("GOODBY_CHATS") or {}
 await e.edit("👋 **گروه‌های دارای قالب**\n\n"+("\n".join(f"{i}. `{k}`" for i,k in enumerate(d,1)) if d else "فهرست خالی است."))
@client.Command(command="CleanGoodbyList")
async def clean(e):
 e.client.DB.del_key("GOODBY_CHATS");await e.edit("🧹 همه قالب‌ها حذف شدند.")
@client.on(events.ChatAction())
async def auto(e):
 try:
  if not(e.user_left or e.user_kicked) or (e.client.DB.get_key("GOODBY_MODE") or "OFF")!="ON":return
  d=e.client.DB.get_key("GOODBY_CHATS") or {};x=d.get(str(e.chat_id),d.get(e.chat_id))
  if not x:return
  m=await e.client.get_messages(int(x["chat_id"]),ids=int(x["msg_id"]))
  if not m:return
  u=await e.get_user();c=await e.get_chat();txt=await add_items(m.text or "",time=True,event=e,user=u,chat=c)
  await e.client.send_message(e.chat_id,txt,file=m.media)
 except Exception as ex:client.LOGS.warning("GoodBy event failed: %s",ex)
