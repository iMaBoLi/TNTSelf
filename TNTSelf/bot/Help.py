from TNTSelf import client
from telethon import Button
from TNTSelf.plugins.MainHelp import STRINGS, CATEGORYS, VARIEBELS, search_category

def usersgethelp(plugin):
    info = client.HELP[plugin]
    text = f"%%**࿇ Plugin:** ( `{plugin}` )%%\n"
    category = search_category(plugin)
    text += f"%%**࿇ Category:** ( `{category}` )%%\n"
    text += f'%%**࿇ Help:** ( `{info["Help"]}` )%%\n'
    text += "⊱┈───╌ ❈ ╌───┈⊰\n"
    for i, command in enumerate(info["Commands"]):
        cname = command.replace("{CMD}", ".")
        ccname = cname.split(" ")[0]
        scname = "`" + cname.replace(" ", "` `") + "`"
        share = f"http://t.me/share/text?text={ccname}"
        text += f"\n[➜]({share}) : " + scname + "\n"
        if info["Commands"][command]:
            text += "\n"
            hcom = info["Commands"][command]
            if "Help" in hcom:
                text += "    **💡 Help:** `" + hcom["Help"] + "`\n"
            if "Input" in hcom:
                for inp in hcom["Input"]:
                    inpinf = hcom["Input"][inp]
                    text += f"    **✏️** `{inp}` : __{inpinf}__\n"
            if "Getid" in hcom:
                text += "    **🆔 GetID:** __" + hcom["Getid"] + "__\n"
            if "Reply" in hcom:
                replyes = ""
                for reply in hcom["Reply"]:
                    replyes += f"__{reply}__ - "
                replyes = replyes[:-3]
                text += "    **↩️ Reply:** " + replyes + "\n"
            if "Vars" in hcom:
                variebels = ""
                for var in hcom["Vars"]:
                    variebels += f"\n          `{var}`"
                text += "    **📍 Variebels:** " + variebels + "\n"
            if "Note" in hcom:
                text += "    **📝 Note:** __" + hcom["Note"] + "__\n"
        if len(info["Commands"]) != (i + 1):
            text += "\n┈━━═ ☆ ═━━┈\n"
    return text

@client.BotCommand(pattern="/help")
async def usershelp(event):
    reply = await event.reply(client.STRINGS["wait"])
    menuser = client.functions.mention(event.sender)
    text = client.getstrings(STRINGS)["main"].format(menuser)
    buttons = []
    for category in CATEGORYS:
        sname = "• " + category + " •"
        buttons.append(Button.inline(sname, data=f"UsersGetCategory:{category}"))
    buttons = client.functions.chunker(buttons, [2,1])
    buttons.append([Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp")])
    await event.reply(text, buttons=buttons)
    await reply.delete()

@client.Callback(data="UsersHelp", onlysubs=False)
async def userscallhelp(event):
    menuser = client.functions.mention(event.sender)
    text = client.getstrings(STRINGS)["main"].format(menuser)
    buttons = []
    for category in CATEGORYS:
        sname = "• " + category + " •"
        buttons.append(Button.inline(sname, data=f"UsersGetCategory:{category}"))
    buttons = client.functions.chunker(buttons, [2,1])
    buttons.append([Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp")])
    await event.edit(text=text, buttons=buttons)

@client.Callback(data="UsersGetCategory\\:(.*)", onlysubs=False)
async def usersgetcategory(event):
    category = str(event.data_match.group(1).decode('utf-8'))
    buttons = []
    if not CATEGORYS[category]:
        return await event.answer(client.getstrings(STRINGS)["notplug"], alert=True)
    for plugin in CATEGORYS[category]:
        buttons.append(Button.inline(f"• {plugin} •", data=f"UsersGetHelp:{plugin}:{category}"))
    buttons = client.functions.chunker(buttons, [2,1])
    buttons.append([Button.inline(client.STRINGS["inline"]["Back"], data="UsersHelp")])
    menuser = client.functions.mention(event.sender)
    text = client.getstrings(STRINGS)["category"].format(menuser, category)
    await event.edit(text=text, buttons=buttons)

@client.Callback(data="UsersGetHelp\\:(.*)\\:(.*)", onlysubs=False)
async def usersgetplugin(event):
    plugin = event.data_match.group(1).decode('utf-8')
    category = event.data_match.group(2).decode('utf-8')
    text = usersgethelp(plugin)
    buttons = [[Button.inline(client.STRINGS["inline"]["Back"], data=f"UsersGetCategory:{category}")]]
    await event.edit(text=text, buttons=buttons)
    