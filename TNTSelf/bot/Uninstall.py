from traceback import format_exc

from TNTSelf import client, config
from TNTSelf.Clients import shutdown
from .common import save_sessions, user_data
from .Menus import main_menu

STRINGS = {
    "uninstall": "✅ **Self Has Been Successfully Removed From The Server.**",
    "uninstalluser": "**֍ ✅ Self For User `{user_id}` Has Been Removed.**",
}


@client.Callback(data="UninstallSelf", onlysubs=False)
async def uninstall_own(event):
    user_id = int(event.sender_id)
    await uninstall_self(user_id, revoke_session=True)
    await event.edit(client.getstrings(STRINGS)["uninstall"], buttons=main_menu(user_id))


@client.Callback(data=r"UninstallUserSelf:(\d+)", onlysubs=False, onlyadmins=True)
async def uninstall_user(event):
    user_id = int(event.data_match.group(1))
    await uninstall_self(user_id, revoke_session=True)
    await event.edit(client.getstrings(STRINGS)["uninstalluser"].format(user_id=user_id))


async def uninstall_self(user_id, revoke_session=False):
    """Stop a Self runtime and remove its server-side session reference.

    Expiry cleanup uses revoke_session=False: disconnecting preserves the Telegram
    authorization, so the owner can import their previously exported StringSession.
    A deliberate manual uninstall may revoke it when explicitly requested.
    """
    user_id = int(user_id)
    telegram_client = client.clients.pop(user_id, None)
    if telegram_client:
        custom_bot = getattr(telegram_client, "bot", None)
        if custom_bot and custom_bot in client._extra_clients:
            client._extra_clients.remove(custom_bot)
            try:
                await shutdown(custom_bot)
            except Exception:
                client.LOGS.exception("Could not disconnect custom bot for %s", user_id)
        try:
            if telegram_client.is_connected:
                if revoke_session:
                    await telegram_client.log_out()
                else:
                    await shutdown(telegram_client)
        except Exception:
            client.LOGS.warning("Could not stop Telegram session for %s:\n%s", user_id, format_exc())
            try:
                await shutdown(telegram_client)
            except Exception:
                pass

    sessions = client.DB.get_key("SESSIONS")
    if not isinstance(sessions, dict):
        sessions = dict(config.SESSIONS)
    sessions.pop(f"User-{user_id}", None)
    save_sessions(sessions)

    data = user_data(user_id)
    data["Runned"] = False
    data["ExTime"] = 0
    client.DB.set_key(user_id, data)
