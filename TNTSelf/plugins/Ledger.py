"""Ledger: personal income and expense book, debts and group cost splitting (دنگ)."""
import csv
import os
import secrets
from datetime import datetime
from zoneinfo import ZoneInfo

import jdatetime

from TNTSelf import client

__NAME__ = "Ledger"
__INFO__ = {
    "Help": "To Track Your Expenses, Incomes, Debts And Split Group Costs!",
    "Commands": {
        "{CMD}Expense <Amount> <Category> <Note>": {"Help": "To Add An Expense ( 250000, 250k, 2.5m )"},
        "{CMD}Income <Amount> <Category> <Note>": {"Help": "To Add An Income"},
        "{CMD}Ledger <Today|Week|Month|Year|1405/09>": {"Help": "To Get A Report With Category Chart"},
        "{CMD}LedgerList <Count>": {"Help": "To See Last Records And Their IDs"},
        "{CMD}LedgerDel <ID>": {"Help": "To Delete A Record"},
        "{CMD}Budget <Amount> <Category>": {"Help": "Monthly Budget, Without Category For Total, 0 To Remove"},
        "{CMD}LedgerExport": {"Help": "To Export All Records As CSV"},
        "{CMD}LedgerClean": {"Help": "To Delete All Income And Expense Records"},
        "{CMD}Lend <Name> <Amount> <Note>": {"Help": "Someone Owes You ( Or Reply Without Name )"},
        "{CMD}Borrow <Name> <Amount> <Note>": {"Help": "You Owe Someone ( Or Reply Without Name )"},
        "{CMD}Debts": {"Help": "To See Who Owes What"},
        "{CMD}Settle <Name> <Amount>": {"Help": "To Settle A Debt Fully Or Partially ( Or Reply )"},
        "{CMD}Dong <Total> <Name1> <Name2> ...": {"Help": "To Split A Cost Equally"},
        "{CMD}Dong": {"Help": "Write One 'Name Paid' Per Next Line To See Who Pays Whom",
                      "Note": ".Dong\nAli 300k\nReza 0\nSara 150k"},
    }
}
client.HELP.update({__NAME__: __INFO__})

ZONE = ZoneInfo("Asia/Tehran")
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
UNITS = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000, "هزار": 1_000, "میلیون": 1_000_000}


def amount_of(raw):
    text = str(raw).translate(DIGITS).replace(",", "").replace("٬", "").strip().lower()
    factor = 1
    for unit, value in UNITS.items():
        if text.endswith(unit):
            text, factor = text[:-len(unit)], value
            break
    try:
        number = float(text) * factor
    except ValueError:
        return None
    return int(number) if 0 <= number < 10 ** 15 else None


def money(value):
    return f"{int(value):,}"


def clean(text, limit=60):
    return " ".join(str(text or "").replace("`", "").replace("*", "").split())[:limit]


def today():
    return jdatetime.date.fromgregorian(date=datetime.now(ZONE).date())


def records(app):
    return app.DB.get_key("LEDGER") or []


def debts(app):
    return app.DB.get_key("LEDGER_DEBTS") or {}


def month_spent(rows, category=None):
    prefix = f"{today().year:04d}/{today().month:02d}"
    return sum(r["amount"] for r in rows if r["kind"] == "out" and r["date"].startswith(prefix)
               and (category is None or r["cat"] == category))


def budget_warnings(app, category):
    budgets = app.DB.get_key("LEDGER_BUDGET") or {}
    lines = []
    for key in ("*", category):
        if key not in budgets:
            continue
        spent = month_spent(records(app), None if key == "*" else key)
        percent = spent * 100 / budgets[key]
        if percent >= 80:
            icon = "🚨" if percent >= 100 else "⚠️"
            name = "Total" if key == "*" else key
            lines.append(f"{icon} Budget `{name}`: {money(spent)} / {money(budgets[key])} ({percent:.0f}%)")
    return "\n".join(lines)


@client.Command(command=r"(Expense|Income)\s+(\S+)(?:\s+(\S+))?(?:\s+([\s\S]+))?")
async def addrecord(event):
    kind = "out" if event.pattern_match.group(1).lower() == "expense" else "in"
    amount = amount_of(event.pattern_match.group(2))
    if not amount:
        return await event.edit("**֍ The Amount Is Not Valid!** Example: `.Expense 250k food lunch`")
    category = clean(event.pattern_match.group(3) or "other", 25)
    note = clean(event.pattern_match.group(4))
    rows = records(event.client)
    number = max((r["id"] for r in rows), default=0) + 1
    date = today()
    rows.append({"id": number, "kind": kind, "amount": amount, "cat": category, "note": note,
                 "date": f"{date.year:04d}/{date.month:02d}/{date.day:02d}"})
    event.client.DB.set_key("LEDGER", rows)
    icon, title = ("💸", "Expense") if kind == "out" else ("💰", "Income")
    text = f"{icon} **{title} #{number}**\n`{money(amount)}` · {category}" + (f"\n📝 {note}" if note else "")
    if kind == "out":
        warning = budget_warnings(event.client, category)
        text += f"\n\n{warning}" if warning else ""
    await event.edit(text)


def select(rows, period):
    now = today()
    period = period.translate(DIGITS).lower()
    stamp = lambda d: f"{d.year:04d}/{d.month:02d}/{d.day:02d}"
    if period == "today":
        return [r for r in rows if r["date"] == stamp(now)], "Today"
    if period == "week":
        start = stamp(now - jdatetime.timedelta(days=6))
        return [r for r in rows if r["date"] >= start], "Last 7 Days"
    if period == "year":
        return [r for r in rows if r["date"].startswith(f"{now.year:04d}/")], f"Year {now.year}"
    if period == "month":
        period = f"{now.year}/{now.month}"
    year, _, month = period.partition("/")
    if year.isdigit() and month.isdigit():
        prefix = f"{int(year):04d}/{int(month):02d}"
        return [r for r in rows if r["date"].startswith(prefix)], prefix
    return None, None


@client.Command(command=r"Ledger(?:\s+(\S+))?")
async def report(event):
    rows, title = select(records(event.client), event.pattern_match.group(1) or "month")
    if rows is None:
        return await event.edit("**֍ Use:** `Today`, `Week`, `Month`, `Year` Or `1405/09`")
    income = sum(r["amount"] for r in rows if r["kind"] == "in")
    spent = sum(r["amount"] for r in rows if r["kind"] == "out")
    lines = [f"**֍ Ledger · {title}**", "", f"**֍ Income:** `{money(income)}`", f"**֍ Expense:** `{money(spent)}`",
             f"**֍ Balance:** `{money(income - spent)}`", f"**֍ Records:** `{len(rows)}`"]
    totals = {}
    for r in rows:
        if r["kind"] == "out":
            totals[r["cat"]] = totals.get(r["cat"], 0) + r["amount"]
    if totals:
        lines += ["", "**֍ Expenses By Category:**"]
        for name, value in sorted(totals.items(), key=lambda x: -x[1])[:12]:
            share = value * 100 / spent
            bar = "▰" * round(share / 10) + "▱" * (10 - round(share / 10))
            lines.append(f"{bar} {share:.0f}% · {name}: `{money(value)}`")
        biggest = max((r for r in rows if r["kind"] == "out"), key=lambda r: r["amount"])
        lines += ["", f"**֍ Biggest:** `{money(biggest['amount'])}` · {biggest['cat']} {biggest['note']}"]
    budgets = event.client.DB.get_key("LEDGER_BUDGET") or {}
    if budgets:
        lines += ["", "**֍ This Month Budgets:**"]
        for key, limit in budgets.items():
            used = month_spent(records(event.client), None if key == "*" else key)
            lines.append(f"• {'Total' if key == '*' else key}: `{money(used)}` / `{money(limit)}`")
    await event.edit("\n".join(lines)[:4000])


@client.Command(command=r"LedgerList(?:\s+(\d+))?")
async def ledgerlist(event):
    count = min(int(event.pattern_match.group(1) or 15), 50)
    rows = records(event.client)[-count:] if count else []
    if not rows:
        return await event.edit("**֍ The Ledger Is Empty!**")
    lines = ["**֍ Last Records:**", ""]
    for r in reversed(rows):
        icon = "💰" if r["kind"] == "in" else "💸"
        lines.append(f"`#{r['id']}` {icon} `{money(r['amount'])}` · {r['cat']} · {r['date']} {r['note'][:25]}")
    await event.edit("\n".join(lines)[:4000])


@client.Command(command=r"LedgerDel\s+(\d+)")
async def ledgerdel(event):
    number = int(event.pattern_match.group(1))
    rows = records(event.client)
    left = [r for r in rows if r["id"] != number]
    if len(left) == len(rows):
        return await event.edit("**֍ Record Not Found!**")
    event.client.DB.set_key("LEDGER", left)
    await event.edit(f"**֍ Record** `#{number}` **Deleted.**")


@client.Command(command=r"Budget\s+(\S+)(?:\s+(.+))?")
async def budget(event):
    amount = amount_of(event.pattern_match.group(1))
    if amount is None:
        return await event.edit("**֍ The Amount Is Not Valid!**")
    words = (event.pattern_match.group(2) or "").split()
    key = clean(words[0], 25) if words else "*"
    budgets = event.client.DB.get_key("LEDGER_BUDGET") or {}
    if amount:
        budgets[key] = amount
    else:
        budgets.pop(key, None)
    event.client.DB.set_key("LEDGER_BUDGET", budgets)
    name = "Total" if key == "*" else key
    await event.edit(f"**֍ Monthly Budget Of** `{name}`: `{money(amount) if amount else 'Removed'}`")


@client.Command(command=r"LedgerExport")
async def ledgerexport(event):
    rows = records(event.client)
    if not rows:
        return await event.edit("**֍ The Ledger Is Empty!**")
    path = event.client.PATH + f"ledger-{secrets.token_hex(3)}.csv"
    try:
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "date", "type", "amount", "category", "note"])
            for r in rows:
                # A leading formula sign would be executed by spreadsheet apps.
                safe = [("'" + v) if v[:1] in "=+-@" else v for v in (r["cat"], r["note"])]
                writer.writerow([r["id"], r["date"], "income" if r["kind"] == "in" else "expense", r["amount"], *safe])
        await event.client.send_file(event.client.REALM, path, caption="**֍ Ledger Export**", force_document=True)
        await event.edit("**֍ The CSV Was Sent To Your Realm Chat.**")
    finally:
        if os.path.exists(path):
            os.remove(path)


@client.Command(command=r"LedgerClean")
async def ledgerclean(event):
    event.client.DB.del_key("LEDGER")
    await event.edit("**֍ All Income And Expense Records Were Deleted.**")


async def person_and_rest(event, raw):
    """(name, remaining words). A reply names the person, otherwise the first word does."""
    words = raw.split()
    if event.is_reply and words and amount_of(words[0]) is not None:
        user = event.reply_message.sender
        name = getattr(user, "first_name", None) or getattr(user, "title", None) or str(event.reply_message.sender_id)
        return clean(name, 30), words
    return (clean(words[0], 30), words[1:]) if words else (None, [])


@client.Command(command=r"(Lend|Borrow)\s+(.+)")
async def adddebt(event):
    lend = event.pattern_match.group(1).lower() == "lend"
    name, rest = await person_and_rest(event, event.pattern_match.group(2))
    amount = amount_of(rest[0]) if rest else None
    if not name or not amount:
        return await event.edit("**֍ Use:** `.Lend Ali 500k note` Or Reply With `.Lend 500k`")
    data = debts(event.client)
    item = data.get(name) or {"balance": 0, "history": []}
    item["balance"] += amount if lend else -amount
    date = today()
    note = clean(" ".join(rest[1:]))
    item["history"] = (item["history"] + [f"{date.month:02d}/{date.day:02d} {'+' if lend else '-'}{money(amount)} {note}"])[-10:]
    if item["balance"]:
        data[name] = item
    else:
        data.pop(name, None)
    event.client.DB.set_key("LEDGER_DEBTS", data)
    await event.edit(debt_line(name, item["balance"]))


def debt_line(name, balance):
    if balance > 0:
        return f"🟢 **{name}** Owes You `{money(balance)}`"
    if balance < 0:
        return f"🔴 You Owe **{name}** `{money(-balance)}`"
    return f"✅ **{name}** Is Settled."


@client.Command(command=r"Debts")
async def showdebts(event):
    data = debts(event.client)
    if not data:
        return await event.edit("**֍ There Are No Debts.**")
    lines = ["**֍ Debts:**", ""]
    for name, item in sorted(data.items(), key=lambda x: -x[1]["balance"]):
        lines.append(debt_line(name, item["balance"]))
        lines += [f"   · {h}" for h in item["history"][-3:]]
    mine = sum(i["balance"] for i in data.values() if i["balance"] > 0)
    owe = -sum(i["balance"] for i in data.values() if i["balance"] < 0)
    lines += ["", f"**֍ To Receive:** `{money(mine)}` · 📤 To Pay: `{money(owe)}`"]
    await event.edit("\n".join(lines)[:4000])


@client.Command(command=r"Settle(?:\s+(.+))?")
async def settle(event):
    raw = event.pattern_match.group(1) or ""
    if event.is_reply and (not raw or amount_of(raw.split()[0]) is not None):
        user = event.reply_message.sender
        name = clean(getattr(user, "first_name", None) or getattr(user, "title", "") or event.reply_message.sender_id, 30)
        rest = raw.split()
    else:
        words = raw.split()
        name, rest = (clean(words[0], 30), words[1:]) if words else (None, [])
    data = debts(event.client)
    if name not in data:
        return await event.edit("**֍ No Debt Found For This Name!**")
    balance = data[name]["balance"]
    paid = amount_of(rest[0]) if rest else abs(balance)
    if paid is None:
        return await event.edit("**֍ The Amount Is Not Valid!**")
    paid = min(paid, abs(balance))
    balance -= paid if balance > 0 else -paid
    if balance:
        data[name]["balance"] = balance
    else:
        data.pop(name)
    event.client.DB.set_key("LEDGER_DEBTS", data)
    await event.edit(debt_line(name, balance))


def transfers(paid):
    """Smallest greedy list of (payer, receiver, amount) that equalizes what everyone paid."""
    total, count = sum(paid.values()), len(paid)
    share, extra = divmod(total, count)
    balance = {name: value - share - (1 if i < extra else 0) for i, (name, value) in enumerate(paid.items())}
    payers = [[n, -v] for n, v in balance.items() if v < 0]
    takers = [[n, v] for n, v in balance.items() if v > 0]
    result = []
    while payers and takers:
        payers.sort(key=lambda x: -x[1])
        takers.sort(key=lambda x: -x[1])
        value = min(payers[0][1], takers[0][1])
        result.append((payers[0][0], takers[0][0], value))
        payers[0][1] -= value
        takers[0][1] -= value
        payers = [p for p in payers if p[1]]
        takers = [t for t in takers if t[1]]
    return result


@client.Command(command=r"Dong(?:\s+([\s\S]+))?")
async def dong(event):
    raw = (event.pattern_match.group(1) or "").strip()
    usage = "**֍ Use:** `.Dong 900k Ali Reza Sara` Or One `Name Paid` Per Line After `.Dong`"
    if "\n" in event.text:
        paid = {}
        for line in raw.splitlines():
            parts = line.rsplit(maxsplit=1)
            value = amount_of(parts[1]) if len(parts) == 2 else None
            if value is None:
                return await event.edit(usage)
            name = clean(parts[0], 30)
            paid[name] = paid.get(name, 0) + value
        if len(paid) < 2:
            return await event.edit(usage)
        total = sum(paid.values())
        lines = ["**֍ Dong**", "", f"**֍ Total:** `{money(total)}` · 👥 `{len(paid)}`",
                 f"**֍ Share:** `{money(total // len(paid))}`", ""]
        result = transfers(paid)
        lines += [f"**֍ {a}** Pays **{b}**: `{money(v)}`" for a, b, v in result] or ["✅ Everyone Is Even."]
    else:
        words = raw.split()
        total = amount_of(words[0]) if words else None
        names = [clean(n, 30) for n in words[1:]]
        if not total or len(names) < 2:
            return await event.edit(usage)
        share, extra = divmod(total, len(names))
        lines = ["**֍ Dong**", "", f"**֍ Total:** `{money(total)}`", ""]
        lines += [f"• **{n}**: `{money(share + (1 if i < extra else 0))}`" for i, n in enumerate(names)]
    await event.edit("\n".join(lines)[:4000])
