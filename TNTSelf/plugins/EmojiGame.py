from TNTSelf import client
from telethon.tl import types

EMOJIS = {
    "Dice": "🎲",
    "Dart": "🎯",
    "Basket": "🏀",
    "Foot": "⚽️",
    "Boll": "🎳",
    "Slot": "🎰",
}

__INFO__ = {
    "Category": "Funs",
    "Name": "Emojis",
    "Info": {
        "Help": "To Send Emoji Games In Chats!",
        "Commands": {
            "{CMD}SE<Emoji>": {
                "Help": "Send Emojis",
                "Input": {
                    "<Emoji>": "Emoji Name",
                },
                "Vars": list(EMOJIS.keys()),
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

@client.Command(command="SE(Dice|Dart|Basket|Foot|Boll|Slot)")
async def gameemojis(event):
    await event.delete()
    emoji = event.pattern_match.group(1).title()
    emoji = EMOJIS[emoji]
    await event.client.send_file(event.chat_id, types.InputMediaDice(emoji))