"""Subscription store: plans, card-to-card and wallet payments, orders and sales reports.

User buttons use ``BUY:<action>:<args>``; admin buttons use ``SHM:<action>:<args>``.
Prices are whole numbers of the currency chosen by the admin.
"""
import asyncio
import io
import csv
import secrets
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import jdatetime
from pyrogram.errors import MessageNotModified

from TNTSelf import client, conversation
from TNTSelf.compat import Button, markup
from .Menus import back_menu, convert_expire
from .Shop import ALPHABET, CODES_KEY, codes, on_purchase
from .common import (all_users, audit, bot_settings, give_trial, has_perm, save_bot_settings,
                     trial_for, user_data)

PLANS_KEY = "SHOP_PLANS"
ORDERS_KEY = "SHOP_ORDERS"
SETTINGS_KEY = "SHOP_SETTINGS"
MAX_PLANS = 20
MAX_ORDERS = 5000
PAGE = 8
MIN_TOPUP = 1000
ZONE = ZoneInfo("Asia/Tehran")


def plans() -> dict:
    return client.DB.get_key(PLANS_KEY) or {}


def orders() -> dict:
    return {"next": 1, "items": {}, **(client.DB.get_key(ORDERS_KEY) or {})}


def store() -> dict:
    return {"card": "", "holder": "", "currency": "Toman", "report": True, **(client.DB.get_key(SETTINGS_KEY) or {})}


def save_orders(data):
    old = sorted((n for n, o in data["items"].items() if o["status"] != "pending"), key=int)
    for number in old[:max(0, len(data["items"]) - MAX_ORDERS)]:
        data["items"].pop(number)
    client.DB.set_key(ORDERS_KEY, data)


def active_plans():
    return sorted(((i, p) for i, p in plans().items() if p["on"]), key=lambda pair: pair[1]["days"])


def money(value):
    return f"{int(value):,} {store()['currency']}"


def price_for(user_id, plan):
    """(price after the saved discount code, percent)."""
    discount = user_data(user_id).get("Discount") or {}
    percent = int(discount.get("percent") or 0)
    return plan["price"] * (100 - percent) // 100, percent


def pending_of(user_id):
    return next((n for n, o in orders()["items"].items() if o["user"] == user_id and o["status"] == "pending"), None)


def new_order(data, user_id, **fields):
    number = str(data["next"])
    data["next"] += 1
    data["items"][number] = {"user": user_id, "at": int(time.time()), "done": 0, "admin": 0,
                             "plan": "", "days": 0, "off": 0, "gift": False, "receipt": 0, **fields}
    return number


def describe(number, order):
    what = "Wallet Top Up" if order["kind"] == "topup" else order["plan"] + (" ( Gift )" if order["gift"] else "")
    return f"#{number} - {what} - {money(order['price'])}"


async def _tell(user_id, text, buttons=None):
    try:
        await client.bot.send_message(int(user_id), text, reply_markup=markup(buttons))
    except Exception as exc:
        client.LOGS.warning("Could not message %s: %s", user_id, exc)


async def _ask(event, prompt, timeout=180):
    await event.answer()
    try:
        response = await conversation.ask(client.bot, event.chat_id, prompt + "\n\nSend /cancel To Abort.",
                                          user_id=event.sender_id, timeout=timeout)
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


def _number(text):
    value = (text or "").strip().replace(",", "").replace("٬", "")
    return int(value) if value.isdecimal() else None  # int() reads Persian digits too


# ------------------------------------------------------------------ delivery
async def deliver(number, order):
    """Give the buyer what a paid order holds."""
    user_id = order["user"]
    if order["kind"] == "topup":
        data = user_data(user_id)
        data["Balance"] = int(data.get("Balance", 0)) + order["price"]
        client.DB.set_key(user_id, data)
        return f"**֍ Order #{number} Is Approved!**\n\n**֍ Wallet Balance:** `{money(data['Balance'])}`"
    minutes = order["days"] * 1440
    if order["gift"]:
        stored = codes()
        code = "".join(secrets.choice(ALPHABET) for _ in range(10))
        stored[code] = {"kind": "time", "value": minutes, "uses": 1, "used": [], "at": int(time.time())}
        client.DB.set_key(CODES_KEY, stored)
        await on_purchase(user_id)
        return (f"**֍ Order #{number} Is Approved!**\n\n**֍ Your Gift Code:** `{code}`\n\n"
                f"Your Friend Can Use It With `/redeem {code}`")
    data = user_data(user_id)
    data["Expires"] = max(0, int(data.get("Expires", 0))) + minutes
    client.DB.set_key(user_id, data)
    await on_purchase(user_id)
    remaining = convert_expire(user_data(user_id)["Expires"])
    return f"**֍ Order #{number} Is Approved!**\n\n**֍ Added:** `{order['days']}` Days\n**֍ Remaining:** `{remaining}`"


# ------------------------------------------------------------------ user pages
def shop_menu(user_id):
    buttons = [[Button.inline(f"{p['title']} - {money(price_for(user_id, p)[0])}", data=f"BUY:plan:{i}", color="green")]
               for i, p in active_plans()]
    trial = trial_for(user_id)
    if trial:
        buttons.insert(0, [Button.inline(f"🧪 Free Trial ( {convert_expire(trial)} )", data="BUY:trial", color="green")])
    buttons.append([Button.inline("👛 Top Up Wallet", data="BUY:topup"),
                    Button.inline("🧾 My Orders", data="BUY:orders")])
    buttons.append([Button.inline("🎟 Redeem Code", data="SH:redeem")])
    buttons.extend(back_menu(user_id))
    return buttons


def shop_text(user_id):
    data = user_data(user_id)
    text = ("**֍ Buy Or Renew Subscription**\n\n"
            f"**֍ Remaining:** `{convert_expire(data.get('Expires', 0))}`\n"
            f"**֍ Wallet:** `{money(data.get('Balance', 0))}`")
    if data.get("Discount"):
        text += f"\n**֍ Your Discount:** `{data['Discount']['percent']}%`"
    return text + "\n\nChoose A Plan:"


def _plan_view(user_id, plan_id, gift):
    plan = plans().get(plan_id)
    price, percent = price_for(user_id, plan)
    text = (f"**֍ {plan['title']}**\n\n**֍ Days:** `{plan['days']}`\n**֍ Price:** `{money(plan['price'])}`")
    if percent:
        text += f"\n**֍ Discount:** `{percent}%`\n**֍ You Pay:** `{money(price)}`"
    text += f"\n**֍ Delivery:** `{'Gift Code For A Friend' if gift else 'Your Account'}`"
    buttons = [
        [Button.inline("💳 Card To Card", data=f"BUY:card:{plan_id}:{gift}", color="green")],
        [Button.inline("👛 Pay From Wallet", data=f"BUY:wallet:{plan_id}:{gift}")],
        [Button.inline("🎁 Buy For Myself" if gift else "🎁 Buy As Gift", data=f"BUY:plan:{plan_id}:{1 - gift}")],
        [Button.inline("↩️ Plans", data="BuyExpire")],
    ]
    return text, buttons


async def _send_receipt(admin, number, order):
    buttons = markup([[Button.inline("✅ Approve", data=f"SHM:ok:{number}"),
                       Button.inline("❌ Reject", data=f"SHM:no:{number}")]])
    await client.bot.send_message(
        admin, f"**֍ New Payment**\n\n**֍ Order:** `{describe(number, order)}`\n**֍ User:** `{order['user']}`")
    await client.bot.copy_message(admin, order["user"], order["receipt"], reply_markup=buttons)


async def _card_payment(event, **fields):
    """Ask for the receipt of a card transfer and queue the order for the admins."""
    user_id, settings = int(event.sender_id), store()
    if not settings["card"]:
        return await event.answer("Card Payment Is Not Available, Contact Support.", show_alert=True)
    if pending_of(user_id):
        return await event.answer("You Already Have A Payment Waiting For Review.", show_alert=True)
    response = await _ask(
        event,
        f"**֍ Transfer** `{money(fields['price'])}` **To:**\n\n`{settings['card']}`\n{settings['holder']}\n\n"
        "Then Send The Receipt Photo Or File Here.", timeout=900)
    if response is None:
        return
    if not (response.photo or response.document):
        return await event.respond("**֍ A Receipt Photo Or File Is Required. Nothing Was Sent.**")
    if pending_of(user_id):
        return await event.respond("**֍ You Already Have A Payment Waiting For Review.**")
    data = orders()
    number = new_order(data, user_id, method="card", status="pending", receipt=response.id, **fields)
    save_orders(data)
    for admin in [a for a in client.ADMINS if has_perm(a, "users")]:
        try:
            await _send_receipt(admin, number, data["items"][number])
        except Exception as exc:
            client.LOGS.warning("Could not send receipt to %s: %s", admin, exc)
    await event.respond(f"**֍ Your Receipt Is Sent. Order #{number} Is Waiting For Review.**",
                        buttons=back_menu(user_id))


@client.Callback(data=r"^BUY:(plan|card|wallet):([0-9]+):?([01]?)$", onlysubs=False)
async def buy(event):
    action, plan_id = event.data_match.group(1), event.data_match.group(2)
    gift = int(event.data_match.group(3) or 0)
    user_id = int(event.sender_id)
    plan = plans().get(plan_id)
    if not plan or not plan["on"]:
        return await event.answer("This Plan Is No Longer Available.", show_alert=True)
    if action == "plan":
        text, buttons = _plan_view(user_id, plan_id, gift)
        return await event.edit(text, buttons=buttons)
    price, percent = price_for(user_id, plan)
    fields = dict(kind="plan", plan=plan["title"], days=plan["days"], price=price, off=percent, gift=bool(gift))
    if action == "card":
        return await _card_payment(event, **fields)
    data = user_data(user_id)
    if int(data.get("Balance", 0)) < price:
        return await event.answer("Your Wallet Balance Is Not Enough.", show_alert=True)
    if pending_of(user_id):
        return await event.answer("You Already Have A Payment Waiting For Review.", show_alert=True)
    # No await until the money is taken and the order stored: a double tap cannot pay twice.
    data["Balance"] = int(data["Balance"]) - price
    client.DB.set_key(user_id, data)
    stored = orders()
    number = new_order(stored, user_id, method="wallet", status="paid", **fields)
    stored["items"][number]["done"] = int(time.time())
    save_orders(stored)
    text = await deliver(number, stored["items"][number])
    await event.edit(text, buttons=back_menu(user_id))


@client.Callback(data=r"^BUY:trial$", onlysubs=False)
async def free_trial(event):
    minutes = give_trial(int(event.sender_id))
    if not minutes:
        return await event.answer("The Free Trial Is Not Available For Your Account.", show_alert=True)
    await event.edit(f"**֍ Your Free Trial Is Active!**\n\n**֍ Time:** `{convert_expire(minutes)}`",
                     buttons=back_menu(event.sender_id))


@client.Callback(data=r"^BUY:topup$", onlysubs=False)
async def topup(event):
    if not store()["card"]:
        return await event.answer("Card Payment Is Not Available, Contact Support.", show_alert=True)
    response = await _ask(event, f"**֍ Send The Amount To Add** ( Minimum `{money(MIN_TOPUP)}` ):")
    if response is None:
        return
    amount = _number(response.raw_text)
    if amount is None or not MIN_TOPUP <= amount <= 10 ** 10:
        return await event.respond("**֍ Invalid Amount.**")
    # The button was answered already, so show the payment step as a new button.
    await event.respond(f"**֍ Amount:** `{money(amount)}`",
                        buttons=[[Button.inline("💳 Send Receipt", data=f"BUY:fill:{amount}", color="green")]])


@client.Callback(data=r"^BUY:fill:([0-9]+)$", onlysubs=False)
async def topup_pay(event):
    amount = int(event.data_match.group(1))
    if amount >= MIN_TOPUP:
        await _card_payment(event, kind="topup", price=amount)


@client.Callback(data=r"^BUY:orders$", onlysubs=False)
async def my_orders(event):
    user_id = int(event.sender_id)
    mine = [(n, o) for n, o in orders()["items"].items() if o["user"] == user_id]
    mine = sorted(mine, key=lambda pair: int(pair[0]), reverse=True)[:10]
    icons = {"paid": "✅", "pending": "⏳", "rejected": "❌", "canceled": "🚫"}
    lines = ["**֍ My Orders**", ""] + [f"{icons[o['status']]} `{describe(n, o)}`" for n, o in mine]
    if not mine:
        lines.append("You Have No Order Yet.")
    buttons = [[Button.inline(f"🚫 Cancel Order #{n}", data=f"BUY:cancel:{n}")]
               for n, o in mine if o["status"] == "pending"]
    buttons.append([Button.inline("↩️ Plans", data="BuyExpire")])
    await event.edit("\n".join(lines), buttons=buttons)


@client.Callback(data=r"^BUY:cancel:([0-9]+)$", onlysubs=False)
async def cancel_order(event):
    data = orders()
    order = data["items"].get(event.data_match.group(1))
    if not order or order["user"] != int(event.sender_id) or order["status"] != "pending":
        return await event.answer("This Order Cannot Be Canceled.", show_alert=True)
    order["status"], order["done"] = "canceled", int(time.time())
    save_orders(data)
    await event.answer("Order Canceled.", show_alert=True)
    await my_orders(event)


# ------------------------------------------------------------------ reports
def ranges():
    now = datetime.now(ZONE)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    month = jdatetime.date.fromgregorian(date=now.date()).replace(day=1).togregorian()
    return {
        "day": ("Today", today.timestamp()),
        "week": ("Last 7 Days", (today - timedelta(days=6)).timestamp()),
        "month": ("This Month", datetime(month.year, month.month, month.day, tzinfo=ZONE).timestamp()),
        "year": ("Last 365 Days", (today - timedelta(days=364)).timestamp()),
        "all": ("All Time", 0),
    }


def report(period):
    title, since = ranges()[period]
    paid = [o for o in orders()["items"].values() if o["status"] == "paid" and o["done"] >= since]
    sold = [o for o in paid if o["kind"] == "plan"]
    received = sum(o["price"] for o in paid if o["method"] == "card")
    users = sum(1 for _, data in all_users() if data.get("PhoneVerified") and data.get("PhoneVerifiedAt", 0) >= since)
    trials = sum(1 for _, data in all_users() if data.get("TrialAt", 0) >= since and data.get("TrialAt"))
    lines = [f"**֍ Sales Report - {title}**", "",
             f"**֍ Money Received:** `{money(received)}`",
             f"**֍ Plans Sold:** `{len(sold)}` ( `{money(sum(o['price'] for o in sold))}` )",
             f"**֍ Gifts:** `{sum(1 for o in sold if o['gift'])}`",
             f"**֍ Buyers:** `{len({o['user'] for o in sold})}`",
             f"**֍ New Users:** `{users}`",
             f"**֍ Free Trials:** `{trials}`"]
    by_plan, by_user = {}, {}
    for order in sold:
        count, total = by_plan.get(order["plan"], (0, 0))
        by_plan[order["plan"]] = (count + 1, total + order["price"])
        by_user[order["user"]] = by_user.get(order["user"], 0) + order["price"]
    if by_plan:
        lines += ["", "**֍ By Plan:**"]
        lines += [f"`{name}` - `{count}` - `{money(total)}`"
                  for name, (count, total) in sorted(by_plan.items(), key=lambda p: -p[1][1])]
        lines += ["", "**֍ Top Buyers:**"]
        lines += [f"`{user}` - `{money(total)}`" for user, total in sorted(by_user.items(), key=lambda p: -p[1])[:5]]
    balance = sum(int(data.get("Balance", 0)) for _, data in all_users())
    pending = sum(1 for o in orders()["items"].values() if o["status"] == "pending")
    lines += ["", f"**֍ Waiting Payments:** `{pending}`", f"**֍ Money In Wallets:** `{money(balance)}`"]
    return "\n".join(lines)


async def daily_report():
    if not store()["report"]:
        return
    since = ranges()["day"][1]
    if not any(o["done"] >= since and o["status"] == "paid" for o in orders()["items"].values()):
        return
    text = report("day")
    for admin in [a for a in client.ADMINS if has_perm(a, "users")]:
        await _tell(admin, text)


client.scheduler.add_job(daily_report, "cron", hour=23, minute=55, id="salesreport", replace_existing=True)


# ------------------------------------------------------------------ admin
def _btn(label, route):
    return Button.inline(label, data=f"SHM:{route}")


HOME = [Button.inline("🏠 Main Menu", data="AD:home")]
BACK = [_btn("⬅️ Store", "home")]


async def _show(event, text, buttons):
    """Edit the button message, or answer with a new one after a question."""
    try:
        await event.edit(text, buttons=buttons)
    except MessageNotModified:
        await event.answer()
    except Exception:
        await event.respond(text, buttons=buttons)


async def _home(event):
    pending = sum(1 for o in orders()["items"].values() if o["status"] == "pending")
    settings = store()
    text = ("**֍ Store**\n\n"
            f"**֍ Plans:** `{len(plans())}`\n**֍ Waiting Payments:** `{pending}`\n"
            f"**֍ Card:** `{settings['card'] or 'Not Set'}` {settings['holder']}\n"
            f"**֍ Currency:** `{settings['currency']}`\n"
            f"**֍ Free Trial:** `{convert_expire(bot_settings()['trial_minutes']) if bot_settings()['trial_minutes'] else 'Off'}`")
    buttons = [
        [_btn(f"⏳ Payments ({pending})", "pending:0"), _btn("📦 Plans", "plans")],
        [_btn("📈 Sales Report", "report:day"), _btn("📄 Export Orders", "csv")],
        [_btn("💳 Card", "card"), _btn("💱 Currency", "currency")],
        [_btn("👛 Change Wallet", "wallet"), _btn("🧪 Free Trial", "trial")],
        [_btn(f"🔔 Daily Report: {'ON' if settings['report'] else 'OFF'}", "daily")],
        HOME,
    ]
    await _show(event, text, buttons)


async def _plans_page(event):
    items = sorted(plans().items(), key=lambda pair: pair[1]["days"])
    lines = ["**֍ Plans**", ""]
    buttons = []
    for plan_id, plan in items:
        state = "🟢" if plan["on"] else "⚪️"
        lines.append(f"{state} **{plan['title']}** - `{plan['days']}d` - `{money(plan['price'])}`")
        buttons.append([_btn(f"{state} {plan['title']}", f"toggle:{plan_id}"), _btn("✏️ Price", f"price:{plan_id}"),
                        _btn("🗑", f"del:{plan_id}")])
    buttons += [[_btn("➕ New Plan", "new")], BACK]
    await _show(event, "\n".join(lines), buttons)


async def _new_plan(event):
    if len(plans()) >= MAX_PLANS:
        return await event.answer(f"The Limit Is {MAX_PLANS} Plans.", show_alert=True)
    response = await _ask(event, "**֍ Send The Plan As** `Name | Days | Price`\n\nExample: `1 Month | 30 | 100000`")
    if response is None:
        return
    parts = [part.strip() for part in (response.raw_text or "").split("|")]
    days, price = (_number(parts[1]), _number(parts[2])) if len(parts) == 3 else (None, None)
    if not parts[0] or len(parts[0]) > 30 or not days or days > 3650 or price is None or price > 10 ** 10:
        return await event.respond("**֍ Wrong Format. Nothing Was Changed.**")
    stored = plans()
    plan_id = str(max((int(i) for i in stored), default=0) + 1)
    stored[plan_id] = {"title": parts[0].replace("`", "'"), "days": days, "price": price, "on": True}
    client.DB.set_key(PLANS_KEY, stored)
    audit(event.sender_id, "plan_new", f"{days}d:{price}")
    await event.respond("**֍ The Plan Is Added.**", buttons=[[_btn("📦 Plans", "plans")]])


async def _plan_action(event, action, plan_id):
    stored = plans()
    plan = stored.get(plan_id)
    if not plan:
        return await _plans_page(event)
    if action == "toggle":
        plan["on"] = not plan["on"]
    elif action == "del":
        stored.pop(plan_id)
    else:
        response = await _ask(event, f"**֍ Send The New Price Of** `{plan['title']}`:")
        if response is None:
            return
        price = _number(response.raw_text)
        if price is None or price > 10 ** 10:
            return await event.respond("**֍ Invalid Number.**")
        stored = plans()
        if plan_id not in stored:
            return
        stored[plan_id]["price"] = price
    client.DB.set_key(PLANS_KEY, stored)
    audit(event.sender_id, f"plan_{action}", plan_id)
    await _plans_page(event)


async def _setting(event, action):
    settings = store()
    if action == "daily":
        settings["report"] = not settings["report"]
    else:
        prompt = ("**֍ Send The Card As** `Number | Holder Name` ( `-` To Remove ):" if action == "card"
                  else "**֍ Send The Currency Name** ( Example: Toman ):")
        response = await _ask(event, prompt)
        if response is None:
            return
        value = (response.raw_text or "").strip().replace("`", "'")
        if not value or len(value) > 100:
            return await event.respond("**֍ Nothing Was Changed.**")
        if action == "card":
            number, _, holder = value.partition("|")
            settings["card"] = "" if value == "-" else number.strip()
            settings["holder"] = "" if value == "-" else holder.strip()
        else:
            settings["currency"] = value[:15]
    client.DB.set_key(SETTINGS_KEY, settings)
    audit(event.sender_id, f"store_{action}")
    await _home(event)


async def _trial(event):
    response = await _ask(event, "**֍ Send The Free Trial Length In Days** ( `0` To Turn It Off ):")
    if response is None:
        return
    days = _number(response.raw_text)
    if days is None or days > 365:
        return await event.respond("**֍ Invalid Number.**")
    settings = bot_settings()
    settings["trial_minutes"] = days * 1440
    save_bot_settings(settings)
    audit(event.sender_id, "store_trial", days)
    await _home(event)


async def _wallet(event):
    response = await _ask(event, "**֍ Send** `UserID Amount` ( Negative Amount Takes Money ):")
    if response is None:
        return
    parts = (response.raw_text or "").replace(",", "").split()
    try:
        user_id, amount = int(parts[0]), int(parts[1])
    except (ValueError, IndexError):
        return await event.respond("**֍ Wrong Format.**")
    if not isinstance(client.DB.get_key(user_id), dict):
        return await event.respond("**֍ This User Is Not Found.**")
    data = user_data(user_id)
    data["Balance"] = max(0, int(data.get("Balance", 0)) + amount)
    client.DB.set_key(user_id, data)
    audit(event.sender_id, "wallet", f"{user_id}:{amount}")
    await _tell(user_id, f"**֍ Your Wallet Balance Is Now** `{money(data['Balance'])}`")
    await event.respond(f"**֍ `{user_id}` Balance:** `{money(data['Balance'])}`", buttons=[BACK])


async def _review(event, approve, number):
    data = orders()
    order = data["items"].get(number)
    if not order or order["status"] != "pending":
        return await event.answer("This Payment Is Already Reviewed.", show_alert=True)
    # The state changes before any await, so two admins cannot approve it twice.
    order["status"] = "paid" if approve else "rejected"
    order["done"], order["admin"] = int(time.time()), int(event.sender_id)
    save_orders(data)
    audit(event.sender_id, "order_ok" if approve else "order_no", number)
    if event.message and event.message.media:  # the receipt: drop its buttons
        try:
            await event.edit(buttons=None)
        except Exception as exc:
            client.LOGS.debug("Could not clear review buttons: %s", exc)
    if approve:
        await _tell(order["user"], await deliver(number, order), back_menu(order["user"]))
    else:
        await _tell(order["user"], f"**֍ Order #{number} Was Rejected.**\n\nContact Support If It Is A Mistake.",
                    [[Button.inline("🎫 Support Ticket", data="SH:support")]])
    await event.answer("Approved." if approve else "Rejected.", show_alert=True)


async def _pending(event, page):
    items = sorted(((n, o) for n, o in orders()["items"].items() if o["status"] == "pending"), key=lambda p: int(p[0]))
    pages = max(1, (len(items) + PAGE - 1) // PAGE)
    page = min(max(0, page), pages - 1)
    buttons = [[_btn(describe(n, o)[:60], f"view:{n}")] for n, o in items[page * PAGE:(page + 1) * PAGE]]
    row = ([_btn("⬅️ Prev", f"pending:{page - 1}")] if page > 0 else []) + \
          ([_btn("Next ➡️", f"pending:{page + 1}")] if page < pages - 1 else [])
    if row:
        buttons.append(row)
    buttons.append(BACK)
    await _show(event, f"**֍ Waiting Payments** ( `{len(items)}` )", buttons)


async def _export(event):
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(["order", "user", "kind", "plan", "days", "price", "discount", "method", "gift", "status",
                     "created", "reviewed", "admin"])
    for number, o in sorted(orders()["items"].items(), key=lambda p: int(p[0])):
        dates = [datetime.fromtimestamp(t, ZONE).strftime("%Y-%m-%d %H:%M") if t else "" for t in (o["at"], o["done"])]
        plan = "'" + o["plan"] if o["plan"].startswith(("=", "+", "-", "@")) else o["plan"]  # not a formula
        writer.writerow([number, o["user"], o["kind"], plan, o["days"], o["price"], o["off"], o["method"],
                         int(o["gift"]), o["status"], *dates, o["admin"] or ""])
    output = io.BytesIO(stream.getvalue().encode("utf-8-sig"))
    output.name = "orders.csv"
    await event.respond("🧾 Orders", file=output, force_document=True)
    await event.answer()


# Permission of every admin action: money settings need "settings", the rest "users".
SETTING_ACTIONS = {"plans", "new", "toggle", "price", "del", "card", "currency", "daily", "wallet", "trial"}


@client.Callback(data=r"^SHM:([a-z]+):?([a-z0-9]*)$", onlysubs=False, onlyadmins=True)
async def store_admin(event):
    action, arg = event.data_match.group(1), event.data_match.group(2)
    if not has_perm(event.sender_id, "settings" if action in SETTING_ACTIONS else "users"):
        return await event.answer("⛔ You Do Not Have Access To This Section.", show_alert=True)
    if action == "home":
        await _home(event)
    elif action == "plans":
        await _plans_page(event)
    elif action == "new":
        await _new_plan(event)
    elif action in ("toggle", "price", "del"):
        await _plan_action(event, action, arg)
    elif action in ("card", "currency", "daily"):
        await _setting(event, action)
    elif action == "wallet":
        await _wallet(event)
    elif action == "trial":
        await _trial(event)
    elif action in ("ok", "no"):
        await _review(event, action == "ok", arg)
    elif action == "pending":
        await _pending(event, int(arg or 0))
    elif action == "view":
        order = orders()["items"].get(arg)
        if not order or order["status"] != "pending":
            return await event.answer("This Payment Is Already Reviewed.", show_alert=True)
        await event.answer()
        await _send_receipt(event.chat_id, arg, order)
    elif action == "report":
        periods = [_btn(label, f"report:{key}") for key, (label, _) in ranges().items()]
        await _show(event, report(arg if arg in ranges() else "day"),
                    [periods[:2], periods[2:4], periods[4:], BACK])
    elif action == "csv":
        await _export(event)
