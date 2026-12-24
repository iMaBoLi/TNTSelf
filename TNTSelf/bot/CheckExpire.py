import asyncio
import time

from TNTSelf import client
from TNTSelf.compat import Button, markup
from .Menus import convert_expire
from .Uninstall import uninstall_self
from .common import user_data

STRINGS = {
    "ended": "**֍ Your Subscription Has Expired. Self Has Been Stopped And Removed From The Server. Your Telegram Session Remains Valid.**",
    "ending": "**֍ Your Subscription Is Running Low:** `{expire}`",
    "revoked": "**֍ The Telegram Session Was Disconnected Or Revoked. Self Has Been Stopped; Reinstall It To Reconnect.**",
}


def _renew():
    return markup([[Button.inline("🛒 Renew Now", data="BuyExpire", color="green")]])


async def checkexpires():
    now = time.time()
    for user_id in list(client.clients):
        data = user_data(user_id)
        expires = max(0, int(data.get("Expires", 0)))
        if not data.get("Runned"):
            continue
        if expires <= 0:
            await uninstall_self(user_id, revoke_session=False)
            try:
                await client.bot.send_message(user_id, client.getstrings(STRINGS, user_id=user_id)["ended"], reply_markup=_renew())
            except Exception:
                client.LOGS.warning("Could not notify user %s about expiry", user_id)
            continue
        last = float(data.get("ExTime") or now)
        elapsed = int((now - last) // 60)
        if elapsed <= 0:
            continue
        elapsed = min(elapsed, expires)
        data["Expires"] = expires - elapsed
        data["ExTime"] = last + elapsed * 60
        client.DB.set_key(user_id, data)
        if data["Expires"] == 0:
            await uninstall_self(user_id, revoke_session=False)
            try:
                await client.bot.send_message(user_id, client.getstrings(STRINGS, user_id=user_id)["ended"])
            except Exception:
                client.LOGS.warning("Could not notify user %s about expiry", user_id)
        elif data["Expires"] in {5, 60, 120, 1440, 2880, 4320, 7200}:
            try:
                await client.bot.send_message(
                    user_id,
                    client.getstrings(STRINGS, user_id=user_id)["ending"].format(expire=convert_expire(data["Expires"])),
                    reply_markup=_renew(),
                )
            except Exception:
                client.LOGS.warning("Could not send expiry reminder to %s", user_id)


async def checkself():
    semaphore = asyncio.Semaphore(5)

    async def inspect_session(user_id, telegram_client):
        async with semaphore:
            data = user_data(user_id)
            authorized = False
            if telegram_client.is_connected:
                try:
                    await telegram_client.get_me()
                    authorized = True
                except Exception:
                    authorized = False

            if authorized:
                if not data.get("Runned") and int(data.get("Expires", 0)) > 0:
                    data["Runned"] = True
                    data["ExTime"] = time.time()
                    client.DB.set_key(user_id, data)
                return

            if data.get("Runned"):
                data["Runned"] = False
                client.DB.set_key(user_id, data)
                try:
                    await client.bot.send_message(
                        user_id,
                        client.getstrings(STRINGS, user_id=user_id)["revoked"],
                    )
                except Exception:
                    client.LOGS.warning(
                        "Could not notify user %s about disconnected session", user_id
                    )

    await asyncio.gather(*(
        inspect_session(user_id, telegram_client)
        for user_id, telegram_client in list(client.clients.items())
    ))


client.scheduler.add_job(checkexpires, "interval", minutes=1, id="bot_check_expiry", replace_existing=True)
client.scheduler.add_job(checkself, "interval", minutes=1, id="bot_check_sessions", replace_existing=True)
