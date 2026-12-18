from TNTSelf import client

__NAME__ = "User Status"
__INFO__ = {
    "Help": "To See Last Seen And Account Flags Of A User!",
    "Commands": {
        "{CMD}UStatus": {
            "Help": "To Get Last Seen, Premium, Verified, Bot, Scam, Fake And Restricted Flags Of A User",
            "Getid": "You Must Reply To User Or Input UserID/UserName"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "info": "**{STR} User Status:** ( {} )\n\n**{STR} Last Seen:** ( `{}` )\n**{STR} DC:** ( `{}` )\n**{STR} Premium:** ( `{}` )\n**{STR} Verified:** ( `{}` )\n**{STR} Bot:** ( `{}` )\n**{STR} Scam:** ( `{}` )\n**{STR} Fake:** ( `{}` )\n**{STR} Restricted:** ( `{}` )\n**{STR} Deleted:** ( `{}` )\n**{STR} Contact:** ( `{}` )\n**{STR} Mutual Contact:** ( `{}` )",
    "error": "**{STR} Could Not Get User Status:** `{}`",
}


def yesno(value):
    return "Yes" if value else "No"


@client.Command(command="UStatus", userid=True)
async def userstatus(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid:
        return await event.edit(client.STRINGS["user"]["all"])
    strings = client.getstrings(STRINGS)
    try:
        user = await event.client.get_users(event.userid)
    except Exception as exc:
        return await event.edit(strings["error"].format(str(exc)[:200]))
    status = user.status.name.replace("_", " ").title() if user.status else "Hidden"
    seen = getattr(user, "last_online_date", None)
    if seen:
        status += f" ( {seen:%Y-%m-%d %H:%M} )"
    text = strings["info"].format(
        client.functions.mention(user), status, getattr(user, "dc_id", None) or "---",
        yesno(getattr(user, "is_premium", False)), yesno(getattr(user, "is_verified", False)),
        yesno(user.is_bot), yesno(getattr(user, "is_scam", False)), yesno(getattr(user, "is_fake", False)),
        yesno(getattr(user, "is_restricted", False)), yesno(getattr(user, "is_deleted", False)),
        yesno(getattr(user, "is_contact", False)), yesno(getattr(user, "is_mutual_contact", False)))
    await event.edit(text)
