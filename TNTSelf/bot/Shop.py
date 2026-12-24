"""Gift and discount codes, friend invitations and support tickets of the manager bot.

User buttons use ``SH:<action>``; admin buttons use ``SHA:<section>:<args>``.
"""
import asyncio
import html
import secrets
import time

from pyrogram import enums

from TNTSelf import client, conversation
from TNTSelf.compat import Button, markup
from .Menus import back_menu, convert_expire
from .common import all_users, audit, has_perm, parse_positive_minutes, user_data

CODES_KEY = "SHOP_CODES"
REFERRAL_KEY = "REFERRAL"
TICKETS_KEY = "TICKETS"
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
MAX_CODES = 300
MAX_CLOSED = 200
TICKET_DELAY = 30
LAST_TICKET = {}  # user -> time of the last ticket message
PAGE = 8


def codes() -> dict:
    return client.DB.get_key(CODES_KEY) or {}


def referral() -> dict:
    return {"on": True, "days": 3, **(client.DB.get_key(REFERRAL_KEY) or {})}


def tickets() -> dict:
    return {"next": 1, "items": {}, **(client.DB.get_key(TICKETS_KEY) or {})}


async def _tell(user_id, text, **kwargs):
    try:
        await client.bot.send_message(int(user_id), text, **kwargs)
        return True
    except Exception as exc:
        client.LOGS.warning("Could not message %s: %s", user_id, exc)
        return False


async def _ask(event, prompt):
    """One reply of the person who pressed the button, or None (cancel / timeout)."""
    await event.answer()
    try:
        response = await conversation.ask(client.bot, event.chat_id, prompt + "\n\nSend /cancel To Abort.",
                                          user_id=event.sender_id)
    except asyncio.TimeoutError:
        await event.respond("**֍ Timed Out. Nothing Was Changed.**")
        return None
    except conversation.AlreadyWaiting:
        await event.respond("**֍ Another Prompt Is Already Waiting For Your Answer. Send /cancel First.**")
        return None
    if (response.raw_text or "").strip().lower() == "/cancel":
        await event.respond("**֍ ↩️ Cancelled.**")
        return None
    return response


# ---------------------------------------------------------------- purchases ---
async def on_purchase(user_id):
    """A user got paid time: use up the discount and reward the person who invited them."""
    user_id = int(user_id)
    data = user_data(user_id)
    data.pop("Discount", None)
    settings = referral()
    referrer = data.get("Referrer")
    reward = bool(settings["on"] and settings["days"] and referrer and not data.get("RefRewarded"))
    if reward:
        data["RefRewarded"] = True
    client.DB.set_key(user_id, data)
    if not reward:
        return
    inviter = user_data(referrer)
    inviter["Expires"] = max(0, int(inviter.get("Expires", 0))) + settings["days"] * 1440
    inviter["RefDays"] = int(inviter.get("RefDays", 0)) + settings["days"]
    client.DB.set_key(int(referrer), inviter)
    await _tell(referrer, f"**֍ One Of Your Friends Bought A Subscription!**\n\n**֍ Your Gift:** `{settings['days']}` Days")


def set_referrer(user_id, text):
    """Remember who invited a new user (``/start ref_<id>``)."""
    parts = (text or "").split()
    if len(parts) < 2 or not parts[1].startswith("ref_") or not parts[1][4:].isdecimal():
        return
    referrer = int(parts[1][4:])
    data = user_data(user_id)
    inviter = client.DB.get_key(referrer)
    if referrer == int(user_id) or data.get("Referrer") or data.get("PhoneVerified"):
        return
    if isinstance(inviter, dict) and inviter.get("PhoneVerified"):
        data["Referrer"] = referrer
        client.DB.set_key(int(user_id), data)


# -------------------------------------------------------------------- codes ---
async def redeem(user_id, code):
    """Apply a code to the user and return the answer text."""
    code = (code or "").strip().upper()
    stored = codes()
    item = stored.get(code)
    if not item:
        return "**֍ This Code Is Not Valid.**"
    if user_id in item["used"]:
        return "**֍ You Have Already Used This Code.**"
    if len(item["used"]) >= item["uses"]:
        return "**֍ This Code Has Been Used Up.**"
    # No await until the use is stored, so a code cannot be spent twice.
    item["used"].append(user_id)
    client.DB.set_key(CODES_KEY, stored)
    data = user_data(user_id)
    if item["kind"] == "off":
        data["Discount"] = {"percent": item["value"], "code": code}
        client.DB.set_key(user_id, data)
        return (f"**֍ Discount Code Saved:** `{item['value']}%`\n\n"
                "It Applies To Your Next Purchase, Contact The Administrator From Buy / Renew.")
    data["Expires"] = max(0, int(data.get("Expires", 0))) + item["value"]
    client.DB.set_key(user_id, data)
    await on_purchase(user_id)
    remaining = convert_expire(user_data(user_id)["Expires"])
    return f"**֍ Code Accepted!**\n\n**֍ Added:** `{convert_expire(item['value'])}`\n**֍ Remaining:** `{remaining}`"


@client.Callback(data=r"^SH:redeem$", onlysubs=False)
async def redeem_button(event):
    response = await _ask(event, "**֍ Send Your Gift Or Discount Code:**")
    if response is None:
        return
    text = await redeem(int(event.sender_id), response.raw_text)
    await event.respond(text, buttons=back_menu(event.sender_id))


@client.BotCommand(pattern=r"/redeem(?:\s+\S+)?")
async def redeem_command(event):
    parts = event.text.split()
    if len(parts) < 2:
        return await event.reply("**֍ Send It Like This:** `/redeem CODE`")
    await event.reply(await redeem(int(event.sender_id), parts[1]))


# ----------------------------------------------------------------- referral ---
@client.Callback(data=r"^SH:invite$", onlysubs=False)
async def invite(event):
    settings, user_id = referral(), int(event.sender_id)
    if not settings["on"]:
        return await event.answer("Invitations Are Currently Closed.", show_alert=True)
    invited = [data for _, data in all_users() if data.get("Referrer") == user_id]
    text = (
        "**֍ Invite Friends**\n\n"
        f"For Every Friend Who Buys A Subscription You Get `{settings['days']}` Free Days.\n\n"
        f"**֍ Your Link:**\n`https://t.me/{client.bot.me.username}?start=ref_{user_id}`\n\n"
        f"**֍ Invited:** `{len(invited)}`\n"
        f"**֍ Bought:** `{sum(1 for data in invited if data.get('RefRewarded'))}`\n"
        f"**֍ Days Earned:** `{user_data(user_id).get('RefDays', 0)}`"
    )
    await event.edit(text, buttons=back_menu(user_id))


# ------------------------------------------------------------------ tickets ---
def _ticket_buttons(number):
    return markup([[Button.inline("↩️ Reply", data=f"SHA:reply:{number}"),
                    Button.inline("✅ Close", data=f"SHA:close:{number}")]])


def _open_ticket(data, user_id):
    return next((number for number, item in data["items"].items() if item["user"] == user_id and item["open"]), None)


def _save_tickets(data):
    closed = sorted((n for n, item in data["items"].items() if not item["open"]), key=int)
    for number in closed[:-MAX_CLOSED]:
        data["items"].pop(number)
    client.DB.set_key(TICKETS_KEY, data)


def _support_admins():
    return [admin for admin in client.ADMINS if has_perm(admin, "users")]


@client.Callback(data=r"^SH:support$", onlysubs=False)
async def support(event):
    user_id = int(event.sender_id)
    if time.time() - LAST_TICKET.get(user_id, 0) < TICKET_DELAY:
        return await event.answer("Please Wait A Moment Before Sending Another Message.", show_alert=True)
    response = await _ask(event, "**֍ Write Your Message For Support (Text Or Media):**")
    if response is None:
        return
    data = tickets()
    number = _open_ticket(data, user_id)
    if number is None:
        number = str(data["next"])
        data["next"] += 1
    data["items"][number] = {"user": user_id, "open": True, "at": int(time.time()),
                             "last": (response.raw_text or "Media")[:200]}
    _save_tickets(data)
    LAST_TICKET[user_id] = time.time()
    sent = False
    for admin in _support_admins():
        if await _tell(admin, f"**֍ Ticket #{number}** From `{user_id}`:"):
            try:
                await response.copy(admin, reply_markup=_ticket_buttons(number))
                sent = True
            except Exception as exc:
                client.LOGS.warning("Could not copy ticket to %s: %s", admin, exc)
    text = f"**֍ Your Message Was Sent. Ticket #{number}**" if sent else \
        f"**֍ Ticket #{number} Is Saved, An Administrator Will See It Soon.**"
    await event.respond(text, buttons=back_menu(user_id))


async def _ticket(event, action, number):
    data = tickets()
    item = data["items"].get(number)
    if not item:
        return await event.answer("This Ticket Does Not Exist.", show_alert=True)
    if action == "view":
        await event.answer()
        buttons = [[Button.inline("↩️ Reply", data=f"SHA:reply:{number}"),
                    Button.inline("✅ Close", data=f"SHA:close:{number}")],
                   [Button.inline("⬅️ Tickets", data="SHA:tickets:0")]]
        return await event.edit(
            f"<b>֍ Ticket #{number}</b>\n\n<b>֍ User:</b> <code>{item['user']}</code>\n"
            f"<b>֍ State:</b> {'Open' if item['open'] else 'Closed'}\n\n"
            f"<blockquote>{html.escape(item['last'])}</blockquote>",
            buttons=buttons, parse_mode=enums.ParseMode.HTML)
    if action == "close":
        if not item["open"]:
            return await event.answer("This Ticket Is Already Closed.", show_alert=True)
        item["open"] = False
        _save_tickets(data)
        audit(event.sender_id, "ticket_close", number)
        await _tell(item["user"], f"**֍ Ticket #{number} Has Been Closed.**")
        return await event.answer("Ticket Closed.", show_alert=True)
    response = await _ask(event, f"**֍ Send The Answer For Ticket #{number} (Text Or Media):**")
    if response is None:
        return
    try:
        await client.bot.send_message(item["user"], f"**֍ Support Answer** ( Ticket #{number} ):")
        await response.copy(item["user"], reply_markup=markup([[Button.inline("↩️ Reply", data="SH:support")]]))
    except Exception as exc:
        return await event.respond(f"**֍ Could Not Send: `{type(exc).__name__}`**")
    audit(event.sender_id, "ticket_reply", number)
    await event.respond("**֍ Sent.**")


# -------------------------------------------------------------------- admin ---
def _admin_btn(label, route):
    return Button.inline(label, data=f"SHA:{route}")


BACK = [Button.inline("🏠 Main Menu", data="AD:home")]


async def _codes_page(event, page=0):
    items = sorted(codes().items(), key=lambda pair: pair[1]["at"], reverse=True)
    pages = max(1, (len(items) + PAGE - 1) // PAGE)
    page = min(max(0, page), pages - 1)
    lines = [f"**֍ Codes** ( `{len(items)}` )", ""]
    buttons = [[_admin_btn("🎁 New Gift Code", "new:time"), _admin_btn("🏷 New Discount", "new:off")]]
    for code, item in items[page * PAGE:(page + 1) * PAGE]:
        value = f"{item['value']}% Off" if item["kind"] == "off" else convert_expire(item["value"])
        lines.append(f"`{code}` - {value} - `{len(item['used'])}/{item['uses']}`")
        buttons.append([_admin_btn(f"🗑 {code}", f"del:{code}")])
    row = []
    if page > 0:
        row.append(_admin_btn("⬅️ Prev", f"codes:{page - 1}"))
    if page < pages - 1:
        row.append(_admin_btn("Next ➡️", f"codes:{page + 1}"))
    if row:
        buttons.append(row)
    buttons.append(BACK)
    await event.edit("\n".join(lines), buttons=buttons)


async def _new_code(event, kind):
    prompt = ("**֍ Send The Subscription Minutes** (`1440*30` = 30 Days):" if kind == "time"
              else "**֍ Send The Discount Percent** (`1-99`):")
    response = await _ask(event, prompt)
    if response is None:
        return
    try:
        value = parse_positive_minutes(response.raw_text)
        if kind == "off" and value > 99:
            raise ValueError("The Percent Must Be Between 1 And 99.")
    except ValueError as exc:
        return await event.respond(f"**֍ Error:** {exc}")
    try:
        response = await conversation.ask(client.bot, event.chat_id, "**֍ How Many Users Can Use It?**",
                                          user_id=event.sender_id)
        uses = int((response.raw_text or "").strip())
        if uses < 1:
            raise ValueError
    except (asyncio.TimeoutError, conversation.AlreadyWaiting, ValueError):
        return await event.respond("**֍ No Code Was Created.**")
    stored = codes()
    if len(stored) >= MAX_CODES:
        return await event.respond(f"**֍ Delete Some Codes First, The Limit Is {MAX_CODES}.**")
    code = "".join(secrets.choice(ALPHABET) for _ in range(10))
    stored[code] = {"kind": kind, "value": value, "uses": uses, "used": [], "at": int(time.time())}
    client.DB.set_key(CODES_KEY, stored)
    audit(event.sender_id, "code_new", f"{kind}:{value}:{uses}")
    await event.respond(f"**֍ The Code Is Created:**\n\n`{code}`\n\nUsers Enter It In Redeem Code Or With `/redeem {code}`",
                        buttons=[[_admin_btn("⬅️ Codes", "codes:0")]])


async def _referral_page(event, action=None):
    settings = referral()
    if action == "toggle":
        settings["on"] = not settings["on"]
    elif action == "days":
        response = await _ask(event, "**֍ Send The Free Days For Every Buying Friend** (`1-365`):")
        if response is None:
            return
        value = (response.raw_text or "").strip()
        if not value.isdecimal() or not 1 <= int(value) <= 365:
            return await event.respond("**֍ Invalid Number.**")
        settings["days"] = int(value)
    if action:
        client.DB.set_key(REFERRAL_KEY, settings)
        audit(event.sender_id, "referral", f"{settings['on']}:{settings['days']}")
    invited = [data for _, data in all_users() if data.get("Referrer")]
    text = (
        "**֍ Invite Friends**\n\n"
        f"**֍ State:** `{'ON' if settings['on'] else 'OFF'}`\n"
        f"**֍ Gift:** `{settings['days']}` Days\n"
        f"**֍ Invited Users:** `{len(invited)}`\n"
        f"**֍ Bought:** `{sum(1 for data in invited if data.get('RefRewarded'))}`"
    )
    buttons = [[_admin_btn("⛔️ Turn OFF" if settings["on"] else "✅ Turn ON", "ref:toggle"),
                _admin_btn("🎁 Gift Days", "ref:days")], BACK]
    if action == "days":
        return await event.respond(text, buttons=buttons)
    await event.edit(text, buttons=buttons)


async def _tickets_page(event, page=0):
    items = sorted(((n, i) for n, i in tickets()["items"].items() if i["open"]), key=lambda p: p[1]["at"])
    pages = max(1, (len(items) + PAGE - 1) // PAGE)
    page = min(max(0, page), pages - 1)
    buttons = [[_admin_btn(f"#{n} · {i['user']} · {i['last'][:20]}", f"view:{n}")]
               for n, i in items[page * PAGE:(page + 1) * PAGE]]
    row = []
    if page > 0:
        row.append(_admin_btn("⬅️ Prev", f"tickets:{page - 1}"))
    if page < pages - 1:
        row.append(_admin_btn("Next ➡️", f"tickets:{page + 1}"))
    if row:
        buttons.append(row)
    buttons.append(BACK)
    await event.edit(f"**֍ Open Tickets** ( `{len(items)}` )", buttons=buttons)


@client.Callback(data=r"^SHA:([a-z]+):?([A-Za-z0-9]*)$", onlysubs=False, onlyadmins=True)
async def admin_router(event):
    section, arg = event.data_match.group(1), event.data_match.group(2)
    if not has_perm(event.sender_id, "users"):
        return await event.answer("⛔ You Do Not Have Access To This Section.", show_alert=True)
    if section == "codes":
        await _codes_page(event, int(arg or 0))
    elif section == "new" and arg in ("time", "off"):
        await _new_code(event, arg)
    elif section == "del":
        stored = codes()
        if stored.pop(arg, None):
            client.DB.set_key(CODES_KEY, stored)
            audit(event.sender_id, "code_del", arg)
        await _codes_page(event)
    elif section == "ref":
        await _referral_page(event, arg or None)
    elif section == "tickets":
        await _tickets_page(event, int(arg or 0))
    elif section in ("view", "reply", "close"):
        await _ticket(event, section, arg)
