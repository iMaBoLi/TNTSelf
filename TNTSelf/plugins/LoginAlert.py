"""List the devices signed in to the account and report new sign-ins."""
import asyncio
from datetime import datetime

from pyrogram import raw

from TNTSelf import client

__NAME__ = "Login Alert"
__INFO__ = {
    "Help": "To See Active Devices And Get Alert Of New Logins!",
    "Commands": {
        "{CMD}Sessions": {"Help": "To Getting Active Devices List"},
        "{CMD}LoginAlert <On-Off>": {"Help": "To Turn On-Off Login Alert", "Note": "Alerts Are Sent To The Realm Chat. Checked Every 2 Minutes."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "list": "**{STR} Active Devices** ( `{}` )**:**",
    "change": "**{STR} The Login Alert Has Been {}!**",
    "error": "**{STR} The Devices List Is Not Received!**\n**{STR} Error:** ( `{}` )",
    "new": "**{STR} New Login To Your Account!**\n\n{}\n\n**{STR} If It Was Not You, End It In Telegram Settings > Devices.**",
}

KEY = "LOGIN_ALERT"


def load(app):
    return {"on": False, "seen": None, **(app.DB.get_key(KEY) or {})}


def save(app, data):
    app.DB.set_key(KEY, data)


async def sessions(app):
    result = await app.invoke(raw.functions.account.GetAuthorizations())
    return sorted(result.authorizations, key=lambda item: item.date_active, reverse=True)


def describe(item):
    date = datetime.fromtimestamp(item.date_created).strftime("%Y-%m-%d %H:%M")
    where = ", ".join(part for part in (item.country, item.region) if part) or "-"
    current = " ( This Self )" if item.current else ""
    return (f"**▪️ {item.device_model or '-'}**{current}\n"
            f"`{item.app_name} {item.app_version}` - `{item.platform} {item.system_version}`\n"
            f"`{item.ip or '-'}` - `{where}` - `{date}`")


async def check(app):
    data = load(app)
    if not data["on"]:
        return
    items = await sessions(app)
    hashes = [str(item.hash) for item in items if not item.current]
    seen = data["seen"]
    if seen is not None:
        for item in items:
            if not item.current and str(item.hash) not in seen:
                await app.send_message(app.REALM, client.getstrings(STRINGS)["new"].format(describe(item)))
    # Stored after sending: a failed alert is tried again on the next check.
    current = load(app)
    current["seen"] = hashes
    save(app, current)


async def check_logins():
    apps = list(client.clients.values())
    for app, result in zip(apps, await asyncio.gather(*(check(app) for app in apps), return_exceptions=True)):
        if isinstance(result, BaseException):
            client.LOGS.warning("Login check of %s failed: %s", app.me.id, result)


client.scheduler.add_job(check_logins, "interval", seconds=120, id="logins", replace_existing=True)


@client.Command(command="Sessions")
async def session_list(event):
    try:
        items = await sessions(event.client)
    except Exception as error:
        return await event.edit(client.getstrings(STRINGS)["error"].format(str(error)[:150]))
    lines = [client.getstrings(STRINGS)["list"].format(len(items))] + [describe(item) for item in items[:15]]
    await event.edit("\n\n".join(lines)[:4000])


@client.Command(command=r"LoginAlert\s+(On|Off)")
async def login_power(event):
    value = event.pattern_match.group(1).lower() == "on"
    # Forget the old list: devices that exist when it is turned on are not new.
    save(event.client, {**load(event.client), "on": value, "seen": None})
    if value:
        try:
            await check(event.client)
        except Exception as error:
            return await event.edit(client.getstrings(STRINGS)["error"].format(str(error)[:150]))
    await event.edit(client.getstrings(STRINGS)["change"].format(client.STRINGS["On"] if value else client.STRINGS["Off"]))
