from TNTSelf import client
from .Variebels import add_items
__NAME__="GoodBy"
__INFO__={"Help":"Configure Per-chat Goodbye Templates With Dynamic Placeholders.","Commands":{"{CMD}Goodby <On-Off>":{"Help":"Enable Or Disable Automatic Goodbye."},"{CMD}SetGoodby":{"Help":"Save Replied Message Or Media As Template.","Reply":["Message","Media"]},"{CMD}DelGoodby":{"Help":"Remove This Chat Template."},"{CMD}GetGoodby":{"Help":"Preview Saved Template."},"{CMD}GoodByList":{"Help":"List Configured Chats."},"{CMD}CleanGoodbyList":{"Help":"Remove All Templates."}}}
client.HELP.update({__NAME__:__INFO__})
@client.Command(command=r"Goodby\s+(On|Off)")
async def mode(e):
 v=e.pattern_match.group(1).upper();e.client.DB.set_key("GOODBY_MODE",v);await e.edit("👋 Auto Goodbye: **"+("Enabled" if v=="ON" else "Disabled")+"**")
@client.Command(command="SetGoodby")
async def setmsg(e):
 if not e.is_group:return await e.edit(client.STRINGS["only"]["Group"])
 if not e.reply_message:return await e.edit("**֍ Reply To The Message Or Media You Want To Use.**")
 saved=await e.reply_message.save();d=e.client.DB.get_key("GOODBY_CHATS") or {};d[str(e.chat_id)]=saved;e.client.DB.set_key("GOODBY_CHATS",d);await e.edit("**֍ ✅ Goodbye Template Saved.**")
@client.Command(command="DelGoodby")
async def delete(e):
 d=e.client.DB.get_key("GOODBY_CHATS") or {};old=d.pop(str(e.chat_id),d.pop(e.chat_id,None))
 if old is None:return await e.edit("**֍ No Template Is Saved.**")
 e.client.DB.set_key("GOODBY_CHATS",d);await e.edit("**֍ 🗑 Template Deleted.**")
@client.Command(command="GetGoodby")
async def preview(e):
 d=e.client.DB.get_key("GOODBY_CHATS") or {};x=d.get(str(e.chat_id),d.get(e.chat_id))
 if not x:return await e.edit("**֍ No Template Is Saved.**")
 try:
  m=await e.client.get_messages(int(x["chat_id"]),ids=int(x["msg_id"]))
  if not m:return await e.edit("**֍ The Template Message Is No Longer Available.**")
  await e.client.send_copy(e.chat_id,m);await e.delete()
 except Exception as ex:await e.edit("**֍ Preview Failed:** "+str(ex)[:140])
@client.Command(command="GoodByList")
async def listing(e):
 d=e.client.DB.get_key("GOODBY_CHATS") or {}
 await e.edit("👋 **CHATS WITH A TEMPLATE**\n\n"+("\n".join(f"{i}. `{k}`" for i,k in enumerate(d,1)) if d else "The List Is Empty."))
@client.Command(command="CleanGoodbyList")
async def clean(e):
 e.client.DB.del_key("GOODBY_CHATS");await e.edit("**֍ 🧹 All Templates Deleted.**")
@client.ChatAction()
async def auto(e):
 try:
  if not(e.user_left or e.user_kicked) or (e.client.DB.get_key("GOODBY_MODE") or "OFF")!="ON":return
  d=e.client.DB.get_key("GOODBY_CHATS") or {};x=d.get(str(e.chat_id),d.get(e.chat_id))
  if not x:return
  m=await e.client.get_messages(int(x["chat_id"]),ids=int(x["msg_id"]))
  if not m:return
  u=await e.get_user();c=await e.get_chat();txt=await add_items(m.text or "",time=True,event=e,user=u,chat=c)
  await e.client.send_copy(e.chat_id,m,text=txt)
 except Exception as ex:client.LOGS.warning("GoodBy event failed: %s",ex)
