from TNTSelf import client
from pyrogram import raw
import asyncio
import random

__NAME__ = "Reaction"
__INFO__ = {
    "Help": "To Setting Send Chat Reactions To Messages!",
    "Commands": {
        "{CMD}Reaction <On-Off>": "Send Reaction For This Chat!",
        "{CMD}ReactionAll <On-Off>": "Send Reaction For All Chats!",
        "{CMD}SetReaction <Mode>": "Set Reaction Emoji!"
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "reactall": "**{STR} The Send Reaction To Messages Has Been {}!**",
    "reactchat": "**{STR} The Send Reaction To Messages For This Chat Has Been {}!**",
    "notreact": "**{STR} The Reaction** ( `{}` ) **Is Not Available!**",
    "setreact": "**{STR} The Reaction Emoji Was Set To** ( `{}` )"
}

@client.Command(command="Reaction (On|Off)")
async def reactionchat(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    acChats = event.client.DB.get_key("REACTION_CHATS") or []
    chatid = event.chat_id
    if change == "ON":
        if chatid not in acChats:
            acChats.append(chatid)
            event.client.DB.set_key("REACTION_CHATS", acChats)
    else:
        if chatid in acChats:
            acChats.remove(chatid)
            event.client.DB.set_key("REACTION_CHATS", acChats)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["reactchat"].format(showchange))

@client.Command(command="ReactionAll (On|Off)")
async def reactionall(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("REACTION_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["reactall"].format(showchange))

@client.Command(command="SetReaction (.*)")
async def setreaction(event):
    await event.edit(client.STRINGS["wait"])
    emoji = event.pattern_match.group(1).lower()
    if emoji not in (await getemojis(event)) and emoji != "random":
        return await event.edit(client.getstrings(STRINGS)["notreact"].format(emoji))
    event.client.DB.set_key("REACTION_EMOJI", emoji)
    await event.edit(client.getstrings(STRINGS)["setreact"].format(emoji.title()))

async def getemojis(event):
    result = await event.client.invoke(raw.functions.messages.GetAvailableReactions(hash=0))
    return [react.reaction for react in getattr(result, "reactions", [])]
 
@client.Command(onlysudo=False, allowedits=False)
async def reaction(event):
    if event.is_sudo or event.is_bot: return
    reacMode = event.client.DB.get_key("REACTION_MODE") or "OFF"
    reacChats = event.client.DB.get_key("REACTION_CHATS") or []
    emoji = event.client.DB.get_key("REACTION_EMOJI") or "random"
    if reacMode == "ON" or event.chat_id in reacChats:
        if emoji == "random":
            emoji = random.choice(await getemojis(event))
        try:
            await event.client.send_reaction(event.chat_id, event.id, emoji)
        except:
            info = await event.client.get_chat(event.chat_id)
            avreacts = [r.emoji for r in getattr(getattr(info, "available_reactions", None), "reactions", None) or [] if getattr(r, "emoji", None)]
            if avreacts:
                await event.client.send_reaction(event.chat_id, event.id, random.choice(avreacts))