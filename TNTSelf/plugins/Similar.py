import asyncio
import difflib

from TNTSelf import client

__NAME__ = "Similar"
__INFO__ = {
    "Help": "Send Similar Commands Of The Plugin You Used, And Suggest The Right Command When You Mistype One.",
    "Commands": {
        "{CMD}Similar <On-Off>": {"Help": "Turn Similar Commands On / Off."},
        "{CMD}SimilarDelete <Seconds>": {"Help": "Auto Delete The Similar-commands Reply After N Seconds (0 = Keep)."},
        "{CMD}SimilarChat <On-Off>": {"Help": "Enable / Disable Similar Commands Only In THIS Chat."},
        "{CMD}SimilarSuggest <On-Off>": {"Help": "Suggest The Closest Command When You Mistype One."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Send Similar Commands Has Been {}!**",
    "similar": "**{STR} Similar Commands:**\n\n",
}


def _db(event):
    return event.client.DB


@client.Command(command="Similar (On|Off)")
async def similarmode(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    _db(event).set_key("SIMILAR_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))


@client.Command(command=r"SimilarDelete (\d+)")
async def similardelete(event):
    secs = min(int(event.pattern_match.group(1)), 3600)
    _db(event).set_key("SIMILAR_DELETE", secs)
    await event.edit("**֍ Similar Auto Delete:** " + (f"`{secs}s`" if secs else "`off`"))


@client.Command(command=r"SimilarChat (On|Off)")
async def similarchat(event):
    on = event.pattern_match.group(1).upper() == "ON"
    ignored = [c for c in (_db(event).get_key("SIMILAR_IGNORE") or []) if c != event.chat_id]
    if not on:
        ignored.append(event.chat_id)
    _db(event).set_key("SIMILAR_IGNORE", ignored)
    await event.edit("**֍ Similar Commands In This Chat:** " + ("`ON`" if on else "`OFF`"))


@client.Command(command=r"SimilarSuggest (On|Off)")
async def similarsuggest(event):
    _db(event).set_key("SIMILAR_SUGGEST", event.pattern_match.group(1).upper())
    await event.edit("**֍ Command Suggestions:** `" + event.pattern_match.group(1).upper() + "`")


def _all_commands():
    out = {}
    for plugin, data in client.HELP.items():
        for command in data.get("Commands", {}):
            simcom = command.replace("{CMD}", client.CMD)
            out.setdefault(simcom.split(" ")[0].lower(), (plugin, simcom))
    return out


def search_Cmd(event):
    query = event.raw_text.split(" ")[0].lower()
    for plugin in client.HELP:
        for command in client.HELP[plugin]["Commands"]:
            simcom = command.replace("{CMD}", client.CMD)
            cname = simcom.split(" ")[0].lower()
            if cname == query:
                return plugin, cname
    return None, None


async def _reply(event, text):
    msg = await event.reply(text)
    secs = _db(event).get_key("SIMILAR_DELETE") or 0
    if secs:
        async def later():
            await asyncio.sleep(secs)
            try:
                await msg.delete()
            except Exception:
                pass
        asyncio.create_task(later())


@client.Command(allowedits=False)
async def sendsimilar(event):
    if not event.text or event.chat_id in (_db(event).get_key("SIMILAR_IGNORE") or []):
        return
    if not event.text.startswith(client.CMD):
        return
    simmode = _db(event).get_key("SIMILAR_MODE") or "OFF"
    if simmode == "ON" and client.functions.checkCmd(event.text):
        plugin, mcom = search_Cmd(event)
        if plugin:
            commands = ""
            for command in client.HELP[plugin]["Commands"]:
                simcom = command.replace("{CMD}", client.CMD)
                if simcom.split(" ")[0].lower() != mcom:
                    commands += f"> `{simcom}`\n"
            if commands:
                await _reply(event, client.getstrings(STRINGS)["similar"] + commands)
            return
    if (_db(event).get_key("SIMILAR_SUGGEST") or "OFF") == "ON":
        word = event.text.split(" ")[0].lower()
        known = _all_commands()
        if word in known or len(word) < 3:
            return
        close = difflib.get_close_matches(word, list(known), n=3, cutoff=0.75)
        if close:
            await _reply(event, "**🤔 Did You Mean:**\n" + "\n".join(f"> `{known[c][1]}`" for c in close))
