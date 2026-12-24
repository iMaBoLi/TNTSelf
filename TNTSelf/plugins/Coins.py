"""Wallet, leaderboard, daily reward, gifts, badges and small bets on top of the game coins."""
import random
import time

from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions import economy

__NAME__ = "Coins"
client.HELP.update({__NAME__: {
    "Help": "Coins For Every Game, With Leaderboards, Daily Rewards, Badges And Bets.",
    "Commands": {
        "{CMD}Coins": {"Help": "To See Your Wallet (Reply To A User To See Theirs)."},
        "{CMD}CoinTop [Wins/Streak/Group]": {"Help": "Leaderboard By Coins, Wins, Best Streak Or Members Of This Group."},
        "{CMD}Daily": {"Help": "To Get The Daily Reward, Bigger Every Day In A Row."},
        "{CMD}Gift <Amount> [User]": {"Help": "To Give Coins (Reply Or Username)."},
        "{CMD}Shop": {"Help": "To See The Badges."},
        "{CMD}Badge <Number>": {"Help": "To Buy Or Wear A Badge."},
        "{CMD}CoinFlip <Amount> <Heads/Tails>": {"Help": "Double Or Nothing."},
        "{CMD}Spin": {"Help": "Lucky Wheel, 20 Coins A Spin."},
        "{CMD}CoinLog": {"Help": "Your Last Coin Changes."},
        "{CMD}GMBank": {
            "Help": "A Bank Panel In The Chat, Where Everyone Can See Their Wallet And Get The Daily Reward.",
            "Note": "In Game Lobbies The Host Can Set A Bet; The Winner Takes It From The Loser."},
    },
}})

SPIN_COST = 20
WHEEL = [(0, 30), (10, 25), (20, 20), (40, 14), (80, 8), (200, 3)]


def me(event):
    economy.remember(event.client.me)
    return event.client.me.id


def wallet_text(uid):
    row = economy.wallet(uid)
    ids = [item[0] for item in economy.ranking()]
    games = row["wins"] + row["losses"] + row["draws"]
    favorite = max(row.get("games") or {"None": 0}, key=(row.get("games") or {"None": 0}).get)
    return "\n".join([
        f"**֍ Wallet Of** {economy.mention(uid, row)}", "",
        f"**֍ Coins:** `{row['coins']}` 🪙",
        f"**֍ Rank:** `{ids.index(uid) + 1}` / `{len(ids)}`",
        f"**֍ Level:** `{economy.level(row)}`",
        f"**֍ Badge:** `{row.get('badge') or 'None'}`",
        f"**֍ Games:** `{games}` (Wins `{row['wins']}`, Losses `{row['losses']}`, Draws `{row['draws']}`)",
        f"**֍ Win Rate:** `{round(row['wins'] * 100 / games) if games else 0}%`",
        f"**֍ Win Streak:** `{row['streak']}` (Best `{row['best']}`)",
        f"**֍ Best Game:** `{favorite}`",
        f"**֍ Daily Streak:** `{row.get('daily_streak', 0)}`",
    ])


@client.Command(command="Coins")
async def coins(event):
    reply = event.reply_message
    if reply and reply.from_user:
        economy.remember(reply.from_user)
        return await event.edit(wallet_text(reply.from_user.id))
    await event.edit(wallet_text(me(event)))


@client.Command(command=r"CoinTop(?:\s+(Coins|Wins|Streak|Group))?")
async def cointop(event):
    mode = (event.pattern_match.group(1) or "coins").lower()
    if mode == "group":
        if not event.is_group:
            return await event.edit(client.STRINGS["only"]["Group"])
        members = set()
        async for member in event.client.get_chat_members(event.chat_id):
            members.add(member.user.id)
        return await event.edit(economy.top_text(only=members, title="Top Players Of This Group"))
    order = {"coins": "coins", "wins": "wins", "streak": "best"}[mode]
    await event.edit(economy.top_text(order, title=f"Top Players By {mode.title()}"))


@client.Command(command="Daily")
async def daily(event):
    uid = me(event)
    amount, streak = economy.daily(uid)
    if not amount:
        return await event.edit(f"**֍ You Already Got The Reward Of Today.**\n\n**֍ Daily Streak:** `{streak}`")
    await event.edit(f"**֍ Daily Reward:** `+{amount}` 🪙\n\n**֍ Daily Streak:** `{streak}`\n"
                     f"**֍ Balance:** `{economy.wallet(uid)['coins']}`")


@client.Command(command=r"Gift\s+(\d+)(?:\s+(\S+))?")
async def gift(event):
    amount, target = int(event.pattern_match.group(1)), event.pattern_match.group(2)
    if target:
        try:
            user = await event.client.get_users(int(target) if target.isdigit() else target)
        except Exception:
            return await event.edit("**֍ The User Was Not Found.**")
    else:
        user = event.reply_message.from_user if event.reply_message else None
    uid = me(event)
    if not user or user.id == uid or user.is_bot:
        return await event.edit("**֍ Reply To A User Or Enter A Username.**")
    if amount < 1 or not economy.change(uid, -amount, f"Gift To {user.id}"):
        return await event.edit("**֍ Your Balance Is Not Enough.**")
    economy.remember(user)
    economy.change(user.id, amount, f"Gift From {uid}")
    await event.edit(f"**֍ {economy.mention(user.id)} Got** `{amount}` 🪙 **From You.**")


@client.Command(command="Shop")
async def shop(event):
    row = economy.wallet(me(event))
    owned = row.get("badges") or []
    lines = ["**֍ Badge Shop**", ""]
    for number, (badge, price) in enumerate(economy.BADGES.items(), 1):
        mark = "✅" if badge in owned else f"`{price}` 🪙"
        lines.append(f"`{number}.` {badge} : {mark}")
    lines += ["", f"**֍ Balance:** `{row['coins']}`", f"**֍ Buy Or Wear:** `{client.CMD}Badge <Number>`"]
    await event.edit("\n".join(lines))


@client.Command(command=r"Badge\s+(\d+)")
async def badge(event):
    number = int(event.pattern_match.group(1))
    names = list(economy.BADGES)
    if not 1 <= number <= len(names):
        return await event.edit("**֍ The Number Is Not Valid.**")
    uid, name = me(event), names[number - 1]
    owned = economy.wallet(uid).get("badges") or []
    if name not in owned and not economy.change(uid, -economy.BADGES[name], f"Badge {name}"):
        return await event.edit("**֍ Your Balance Is Not Enough.**")
    data = economy.book()
    row = economy.row_of(data, uid)
    row["badges"] = sorted(set(owned) | {name})
    row["badge"] = name
    economy.save(data)
    await event.edit(f"**֍ You Are Wearing** {name}")


@client.Command(command=r"CoinFlip\s+(\d+)\s+(Heads|Tails)", allowedits=False)
async def coinflip(event):
    amount, side = int(event.pattern_match.group(1)), event.pattern_match.group(2).title()
    uid = me(event)
    if not 1 <= amount <= economy.wallet(uid)["coins"]:
        return await event.edit("**֍ Your Balance Is Not Enough.**")
    found = random.choice(["Heads", "Tails"])
    change = amount if found == side else -amount
    economy.change(uid, change, "Coin Flip")
    await event.edit(f"**֍ The Coin Shows** `{found}`\n\n**֍ Result:** `{change:+}` 🪙\n"
                     f"**֍ Balance:** `{economy.wallet(uid)['coins']}`")


@client.Command(command="Spin", allowedits=False)
async def spin(event):
    uid = me(event)
    if not economy.change(uid, -SPIN_COST, "Lucky Wheel"):
        return await event.edit("**֍ Your Balance Is Not Enough.**")
    prize = random.choices([value for value, _ in WHEEL], [weight for _, weight in WHEEL])[0]
    if prize:
        economy.change(uid, prize, "Lucky Wheel Prize")
    await event.edit(f"**֍ The Wheel Stopped On** `{prize}` 🪙\n\n**֍ Balance:** `{economy.wallet(uid)['coins']}`")


@client.Command(command="CoinLog")
async def coinlog(event):
    rows = economy.wallet(me(event)).get("log") or []
    if not rows:
        return await event.edit("**֍ No Coin Change Has Been Recorded Yet.**")
    lines = [f"`{time.strftime('%m/%d %H:%M', time.localtime(when))}` `{amount:+}` {reason}"
             for when, amount, reason in reversed(rows)]
    await event.edit("**֍ Coin History**\n\n" + "\n".join(lines))


def panel():
    text = ("**֍ TNTSelf Bank**\n\n**֍ Play Games, Win Coins, Climb The Board.**\n"
            "**֍ Use The Buttons Below:**")
    rows = [[Button.inline("👛 My Wallet", "Bank:wallet"), Button.inline("🎁 Daily", "Bank:daily")],
            [Button.inline("🏆 Top Coins", "Bank:coins"), Button.inline("⚔️ Top Wins", "Bank:wins"),
             Button.inline("🔥 Streaks", "Bank:best")],
            [Button.inline("🔙 Back", "Bank:home")]]
    return text, rows


@client.Command(command="GMBank")
async def bank(event):
    result = await event.client.inline_query(client.bot.me.username, "BankPANEL")
    await result[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="^BankPANEL$")
async def bank_inline(event):
    text, rows = panel()
    await event.answer([event.builder.article("TNTSelf - Bank 🪙", text=text, buttons=rows)], cache_time=0)


@client.Callback(data=r"^Bank:(\w+)$", onlysubs=False)
async def bank_callback(event):
    action = event.data_match.group(1).decode("utf-8")
    uid = event.sender_id
    text, rows = panel()
    if action == "wallet":
        row = economy.wallet(uid)
        return await event.answer(
            f"🪙 Coins: {row['coins']}\nLevel: {economy.level(row)}\nWins: {row['wins']}  Losses: {row['losses']}\n"
            f"Streak: {row['streak']} (Best {row['best']})", alert=True)
    if action == "daily":
        amount, streak = economy.daily(uid)
        return await event.answer(
            f"🎁 +{amount} Coins! Daily Streak: {streak}" if amount else "You Already Got The Reward Of Today.",
            alert=True)
    if action in ("coins", "wins", "best"):
        title = {"coins": "Top Players By Coins", "wins": "Top Players By Wins", "best": "Top Win Streaks"}[action]
        return await event.edit(text=economy.top_text(action, title=title), buttons=rows)
    await event.edit(text=text, buttons=rows)
