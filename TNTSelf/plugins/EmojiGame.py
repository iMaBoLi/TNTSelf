from TNTSelf import client
from TNTSelf import tl as types

EMOJIS = {
    "Dice": "🎲",
    "Dart": "🎯",
    "Basket": "🏀",
    "Foot": "⚽️",
    "Boll": "🎳",
    "Slot": "🎰",
}

__NAME__ = "Emojis"
__INFO__ = {
    "Help": "To Send Emoji Games In Chats!",
    "Commands": {
        "{CMD}SE<Emoji>": {
            "Input": {
                "<Emoji>": "Emoji Name"
            },
            "Vars": list(EMOJIS.keys())
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

@client.Command(command="SE(Dice|Dart|Basket|Foot|Boll|Slot)")
async def gameemojis(event):
    await event.delete()
    emoji = event.pattern_match.group(1).title()
    emoji = EMOJIS[emoji]
    await event.client.send_file(event.chat_id, types.InputMediaDice(emoji))