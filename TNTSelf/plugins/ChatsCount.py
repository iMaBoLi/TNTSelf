from TNTSelf import client
from telethon import types

__INFO__ = {
    "Category": "Account",
    "Name": "Chats Count",
    "Info": {
        "Help": "To Get Chats Count Of Your Account!",
        "Commands": {
            "{CMD}CCount": {
                "Help": "To Get Count",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "count": """
**{STR} Account Chats:**\n
**   • All Chats:** ( `{}` )\n
**   • Privates:** ( `{}` )
**   • Bots:** ( `{}` )\n
**   • SuperGroups:** ( `{}` )
**   • Groups:** ( `{}` )
**   • Groups Admin:** 
**      - Creator:** ( `{}` )
**      - Admin:** ( `{}` )\n
**   • Channels:** ( `{}` )
**   • Channels Admin:** 
**      - Creator:** ( `{}` )
**      - Admin:** ( `{}` )
""",
}

@client.Command(command="CCount")
async def chatcounts(event):
    await event.edit(client.STRINGS["wait"])
    allchats, users, groups, sgroups, channels, bots = 0,0,0,0,0,0
    crch, crgrp, adch, adgrp = 0,0,0,0
    async for dialog in event.client.iter_dialogs():
        allchats += 1
        entity = dialog.entity
        if isinstance(entity, types.User):
            if entity.bot:
                bots += 1
            else:
                users += 1
        elif isinstance(entity, types.Channel):
            if entity.megagroup:
                sgroups += 1
                if entity.creator:
                    crgrp += 1
                elif entity.admin_rights:
                    adgrp += 1
            elif entity.broadcast:
                channels += 1
                if entity.creator:
                    crch += 1
                elif entity.admin_rights:
                    adch += 1
            else:
                groups += 1
                if entity.creator:
                    crgrp += 1
                elif entity.admin_rights:
                    adgrp += 1
        elif isinstance(entity, types.Chat):
            groups += 1
            if entity.creator:
                crgrp += 1
            elif entity.admin_rights:
                adgrp += 1
    text = client.getstrings(STRINGS)["count"].format(allchats, users, bots, sgroups, groups, crgrp, adgrp, channels, crch, adch)
    await event.edit(text)