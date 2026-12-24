from TNTSelf import client
from pyrogram import enums

__NAME__ = "Chats Count"
__INFO__ = {
    "Help": "To Get Chats Count Of Your Account!",
    "Commands": {
        "{CMD}CCount": {
            "Help": "To Get Count"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "count": """
**{STR} Account Chats:**\n
**   ֍ All Chats:** ( `{}` )\n
**   ֍ Privates:** ( `{}` )
**   ֍ Bots:** ( `{}` )\n
**   ֍ SuperGroups:** ( `{}` )
**   ֍ Groups:** ( `{}` )
**   ֍ Groups Admin:** 
**      ֍ Creator:** ( `{}` )
**      ֍ Admin:** ( `{}` )\n
**   ֍ Channels:** ( `{}` )
**   ֍ Channels Admin:** 
**      ֍ Creator:** ( `{}` )
**      ֍ Admin:** ( `{}` )
""",
}

@client.Command(command="CCount")
async def chatcounts(event):
    await event.edit(client.STRINGS["wait"])
    allchats, users, groups, sgroups, channels, bots = 0,0,0,0,0,0
    crch, crgrp, adch, adgrp = 0,0,0,0
    async for dialog in event.client.get_dialogs():
        allchats += 1
        entity = dialog.chat
        creator = bool(getattr(entity, "is_creator", False))
        admin = bool(getattr(entity, "is_admin", False))
        if entity.type == enums.ChatType.BOT:
            bots += 1
        elif entity.type == enums.ChatType.PRIVATE:
            users += 1
        elif entity.type == enums.ChatType.SUPERGROUP:
            sgroups += 1
            if creator:
                crgrp += 1
            elif admin:
                adgrp += 1
        elif entity.type == enums.ChatType.CHANNEL:
            channels += 1
            if creator:
                crch += 1
            elif admin:
                adch += 1
        elif entity.type == enums.ChatType.GROUP:
            groups += 1
            if creator:
                crgrp += 1
            elif admin:
                adgrp += 1
    text = client.getstrings(STRINGS)["count"].format(allchats, users, bots, sgroups, groups, crgrp, adgrp, channels, crch, adch)
    await event.edit(text)