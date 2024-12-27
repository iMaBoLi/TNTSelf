from TNTSelf.bot import BOT
from TNTSelf.bot.events import Command

@Command(pattern="/addvip")
async def addvip(event):
    async with BOT.conversation(event.chat_id) as conv:
        send = await event.respond("**• Ok, Send UserID To Add In Vip List:**")
        response = await conv.get_response(send.id)
        userid = int(response.text)
    vipusers = BOT.DB.get_key("VIP_USERS") or []
    vipusers.append(userid)
    BOT.DB.set_key("VIP_USERS", vipusers)
    INFO = await BOT.get_entity(userid)
    mention = BOT.client.functions.mention(INFO)
    await event.reply(f"**• User ( {memtion} ) Is Added To Vip List!**")
    
@Command(pattern="/delvip")
async def delvip(event):
    async with BOT.conversation(event.chat_id) as conv:
        send = await event.respond("**• Ok, Send UserID To Delete From Vip List:**")
        response = await conv.get_response(send.id)
        userid = int(response.text)
    vipusers = BOT.DB.get_key("VIP_USERS") or []
    if userid in vipusers:
        del vipusers[userid]
    BOT.DB.set_key("VIP_USERS", vipusers)
    INFO = await BOT.get_entity(userid)
    mention = BOT.client.functions.mention(INFO)
    await event.reply(f"**• User ( {memtion} ) Is Deleted From Vip List!**")
    
@Command(pattern="/viplist")
async def viplist(event):
    vipusers = BOT.DB.get_key("VIP_USERS") or []
    if not vipusers:
        return await event.reply("**• The Vip List Is Empty!**")
    text = "**• The Vip List:**\n\n"
    for vip in vipusers:
        text += f"• `{vip}`\n"
    await event.reply(text)
    
@Command(pattern="/cleanvip")
async def cleanvip(event):
    BOT.DB.set_key("VIP_USERS", [])
    await event.reply("**• The Vip List Is Cleaned!**")