"""Hokm (حکم): four players in two teams. The table is in the group, each hand is in the bot's private chat."""
import random
import secrets
import time

from TNTSelf import client
from TNTSelf.compat import Button, markup

__NAME__ = "Hokm"
client.HELP.update({__NAME__: {
    "Help": "To Play Hokm (4 Players, 2 Teams)!",
    "Commands": {
        "{CMD}GMHokm": {
            "Help": "To Create A Game",
            "Note": "Every player must have started the bot; cards are sent there as buttons."
        },
        "{CMD}HokmTop": {"Help": "To See The Leaderboard"},
    },
}})

SUITS = ["♠️", "♥️", "♣️", "♦️"]
RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
TARGETS = [7, 3, 1]
STATS_KEY = "HOKM_STATS"
GAMES = {}


def card_name(card):
    return f"{SUITS[card // 13]} {RANKS[card % 13]}"


def clean(name):
    for char in "*_`[]|~":
        name = name.replace(char, "")
    return " ".join(name.split())[:20]


def name_of(game, seat):
    uid = game["players"][seat]
    return f"[{game['names'][uid]}](tg://user?id={uid})"


def button(game, label, action, arg=0):
    return Button.inline(label, data=f"Hk:{game['id']}:{action}:{arg}")


def winner_of(trick, trump):
    """``trick`` is [(seat, card)] in play order; returns the winning seat."""
    lead = trick[0][1] // 13

    def strength(item):
        suit, rank = divmod(item[1], 13)
        return (2 if suit == trump else 1 if suit == lead else 0, rank)
    return max(trick, key=strength)[0]


def legal(hand, trick, card):
    if not trick:
        return True
    lead = trick[0][1] // 13
    return card // 13 == lead or all(c // 13 != lead for c in hand)


# ------------------------------------------------------------------ views
def lobby_view(game):
    lines = ["**🃏 بازی حکم**", ""]
    for seat in range(4):
        who = name_of(game, seat) if seat < len(game["players"]) else "..."
        lines.append(f"{'تیم ۱' if seat % 2 == 0 else 'تیم ۲'} - {who}")
    lines += ["", "هر بازیکن باید ربات را استارت کرده باشد."]
    rows = [[button(game, f"امتیاز پایان: {game['target']}", "opt")],
            [button(game, "ورود / خروج", "join"), button(game, "قاطی کردن تیم‌ها", "mix")],
            [button(game, "شروع", "start"), button(game, "لغو", "cancel")]]
    return "\n".join(lines), rows


def table_view(game):
    trump = SUITS[game["trump"]] if game["trump"] is not None else "در حال انتخاب"
    lines = [f"**🃏 حکم · دست {game['hand_no']}**", "",
             f"حاکم: {name_of(game, game['hakem'])}", f"حکم: {trump}",
             f"دست‌ها: تیم ۱ `{game['tricks'][0]}` - تیم ۲ `{game['tricks'][1]}`",
             f"امتیاز (تا {game['target']}): تیم ۱ `{game['score'][0]}` - تیم ۲ `{game['score'][1]}`", ""]
    for seat in range(4):
        played = next((card_name(c) for s, c in game["trick"] if s == seat), "")
        turn = "👈" if game["trump"] is not None and seat == game["turn"] else ""
        lines.append(f"{'۱' if seat % 2 == 0 else '۲'} | {name_of(game, seat)}: {played} {turn}")
    if game["last"]:
        lines += ["", game["last"]]
    rows = [[button(game, "دست من", "mine"), button(game, "ارسال دوباره کارت‌ها", "resend")],
            [button(game, "لغو بازی", "cancel")]]
    return "\n".join(lines), rows


def hand_view(game, seat):
    hand = game["hands"][seat]
    cards = [button(game, card_name(c), "card", c) for c in hand]
    rows = [cards[i:i + 4] for i in range(0, len(cards), 4)]
    if game["trump"] is None:
        text = "کارت‌های اول شما:\n" + "  ".join(map(card_name, hand))
        rows = [[button(game, suit, "trump", i) for i, suit in enumerate(SUITS)]] if seat == game["hakem"] else []
        if rows:
            text += "\n\nشما حاکم هستید. حکم را انتخاب کنید."
        return text, rows
    text = f"حکم: {SUITS[game['trump']]}"
    if game["trick"]:
        text += "\nروی میز: " + "  ".join(f"{game['names'][game['players'][s]]} {card_name(c)}"
                                          for s, c in game["trick"])
    text += "\n\nنوبت شماست." if seat == game["turn"] else "\n\nمنتظر نوبت بمانید."
    return text, rows


# ------------------------------------------------------------------ messaging
async def show_table(game, view=None):
    text, rows = view or table_view(game)
    try:
        await client.bot.edit_inline_text(game["message"], text, reply_markup=markup(rows))
    except Exception:
        client.LOGS.debug("Hokm table edit failed", exc_info=True)


async def send_hand(game, seat):
    """Send a fresh private message (so the player is notified) and drop the old one."""
    uid = game["players"][seat]
    text, rows = hand_view(game, seat)
    old = game["dm"].pop(uid, None)
    try:
        if old:
            await client.bot.delete_messages(uid, old)
        sent = await client.bot.send_message(uid, text, reply_markup=markup(rows))
        game["dm"][uid] = sent.id
    except Exception:
        client.LOGS.debug("Could not message a Hokm player", exc_info=True)


def deal(game):
    deck = list(range(52))
    random.shuffle(deck)
    hakem = game["hakem"]
    order = [(hakem + i) % 4 for i in range(4)]
    game["hands"] = [[], [], [], []]
    for index, seat in enumerate(order):
        game["hands"][seat] = sorted(deck[index * 5:index * 5 + 5])
    game["deck"] = deck[20:]
    game.update(trump=None, tricks=[0, 0], trick=[], turn=hakem)
    game["hand_no"] += 1


def complete_deal(game):
    for seat in range(4):
        game["hands"][seat] = sorted(game["hands"][seat] + game["deck"][seat * 8:seat * 8 + 8])


def save_result(game, team):
    stats = client.DB.get_key(STATS_KEY) or {}
    for seat, uid in enumerate(game["players"]):
        row = stats.get(str(uid)) or {"games": 0, "wins": 0}
        row["name"] = game["names"][uid]
        row["games"] += 1
        row["wins"] += int(seat % 2 == team)
        stats[str(uid)] = row
    client.DB.set_key(STATS_KEY, stats)


def top_text():
    stats = client.DB.get_key(STATS_KEY) or {}
    if not stats:
        return "هنوز هیچ بازی ثبت نشده است."
    rows = sorted(stats.values(), key=lambda r: (-r["wins"], r["games"]))[:10]
    return "برترین‌های حکم\n" + "\n".join(
        f"{i}. {r['name'][:12]}: {r['wins']} برد از {r['games']}" for i, r in enumerate(rows, 1))


async def end_hand(game, team):
    """Score a hand. Winning 7-0 (kot) is worth 2, or 3 against the hakem's team."""
    hakem_team = game["hakem"] % 2
    points = 1
    if game["tricks"][1 - team] == 0:
        points = 2 if team == hakem_team else 3
    game["score"][team] += points
    result = f"تیم {team + 1} دست را برد (+{points})."
    if game["score"][team] >= game["target"]:
        GAMES.pop(game["id"], None)
        save_result(game, team)
        winners = " و ".join(name_of(game, seat) for seat in (team, team + 2))
        return await show_table(game, (f"**🏆 پایان بازی حکم**\n\nبرنده: {winners}\n"
                                       f"نتیجه: `{game['score'][0]}` - `{game['score'][1]}`", []))
    if team != hakem_team:
        game["hakem"] = (game["hakem"] + 1) % 4
    game["last"] = result
    deal(game)
    await show_table(game)
    for seat in range(4):
        await send_hand(game, seat)


# ------------------------------------------------------------------ handlers
@client.Command(command="GMHokm")
async def hokmgame(event):
    await event.edit(client.STRINGS["wait"])
    result = await event.client.inline_query(client.bot.me.username, "HokmGAME")
    await result[0].click(event.chat_id)
    await event.delete()


@client.Command(command="HokmTop")
async def hokmtop(event):
    await event.edit(top_text())


@client.Inline(pattern="^HokmGAME$")
async def inlinehokm(event):
    for gid, old in list(GAMES.items()):
        if time.time() - old["created"] > 6 * 3600:
            GAMES.pop(gid)
    gid, uid = secrets.token_hex(4), event.sender_id
    first = clean(getattr(event.from_user, "first_name", None) or "") or str(uid)
    game = {"id": gid, "host": uid, "players": [uid], "names": {uid: first}, "target": TARGETS[0],
            "phase": "lobby", "dm": {}, "created": time.time()}
    GAMES[gid] = game
    text, rows = lobby_view(game)
    await event.answer([event.builder.article("TNTSelf - Hokm 🃏", text=text, buttons=rows)], cache_time=0)


@client.Callback(data=r"^Hk:([0-9a-f]+):([a-z]+):(\d+)$", onlysubs=False)
async def hokmcallback(event):
    gid = event.data_match.group(1).decode("utf-8")
    action = event.data_match.group(2).decode("utf-8")
    arg = int(event.data_match.group(3))
    game, uid = GAMES.get(gid), event.sender_id
    if not game:
        return await event.answer("این بازی تمام شده یا پیدا نشد.", alert=True)
    if event.inline_message_id:
        game["message"] = event.inline_message_id
    host = uid == game["host"]

    if action == "cancel":
        if not host:
            return await event.answer("فقط سازنده می‌تواند لغو کند.", alert=True)
        GAMES.pop(gid, None)
        return await event.edit("**بازی توسط سازنده لغو شد.**")

    if game["phase"] == "lobby":
        if action == "join":
            if host:
                return await event.answer("سازنده همیشه در بازی است.", alert=True)
            if uid in game["players"]:
                game["players"].remove(uid)
            elif len(game["players"]) >= 4:
                return await event.answer("ظرفیت تکمیل است.", alert=True)
            else:
                game["players"].append(uid)
                game["names"][uid] = clean(getattr(event.from_user, "first_name", None) or "") or str(uid)
        elif action in ("opt", "mix", "start"):
            if not host:
                return await event.answer("فقط سازنده می‌تواند.", alert=True)
            if action == "opt":
                game["target"] = TARGETS[(TARGETS.index(game["target"]) + 1) % len(TARGETS)]
            elif action == "mix":
                random.shuffle(game["players"])
            else:
                if len(game["players"]) != 4:
                    return await event.answer("۴ بازیکن لازم است.", alert=True)
                game.update(phase="play", score=[0, 0], hand_no=0, hakem=random.randrange(4), last="")
                deal(game)
                await show_table(game)
                for seat in range(4):
                    await send_hand(game, seat)
                return
        else:
            return await event.answer()
        text, rows = lobby_view(game)
        return await event.edit(text=text, buttons=rows)

    if uid not in game["players"]:
        return await event.answer("شما در این بازی نیستید.", alert=True)
    seat = game["players"].index(uid)

    if action == "mine":
        hand = "\n".join(" ".join(card_name(c) for c in game["hands"][seat] if c // 13 == suit)
                         for suit in range(4) if any(c // 13 == suit for c in game["hands"][seat]))
        return await event.answer(hand[:200] or "-", alert=True)
    if action == "resend":
        await send_hand(game, seat)
        return await event.answer("کارت‌ها در پیوی ربات فرستاده شد.")
    if action == "trump":
        if seat != game["hakem"] or game["trump"] is not None or arg > 3:
            return await event.answer("الان نمی‌توانید حکم انتخاب کنید.", alert=True)
        game["trump"] = arg
        complete_deal(game)
        await event.answer(f"حکم: {SUITS[arg]}")
        await show_table(game)
        for other in range(4):
            await send_hand(game, other)
        return
    if action != "card":
        return await event.answer()

    if game["trump"] is None:
        return await event.answer("حکم هنوز انتخاب نشده است.", alert=True)
    if seat != game["turn"]:
        return await event.answer("نوبت شما نیست.", alert=True)
    hand = game["hands"][seat]
    if arg not in hand:
        return await event.answer("این کارت را ندارید.", alert=True)
    if not legal(hand, game["trick"], arg):
        return await event.answer("باید از خال زمینه بازی کنید.", alert=True)
    # All state changes happen before the first await, so a double tap cannot play twice.
    hand.remove(arg)
    game["trick"].append((seat, arg))
    finished_team = None
    if len(game["trick"]) < 4:
        game["turn"] = (seat + 1) % 4
    else:
        best = winner_of(game["trick"], game["trump"])
        team = best % 2
        game["tricks"][team] += 1
        game["last"] = ("دست قبل: " + "  ".join(card_name(c) for _, c in game["trick"])
                        + f" - برد: {game['names'][game['players'][best]]}")
        game["trick"], game["turn"] = [], best
        if game["tricks"][team] >= 7:
            finished_team = team
            game["turn"] = -1
    await event.answer(card_name(arg))
    text, rows = hand_view(game, seat)
    await event.edit(text=text, buttons=rows)
    if finished_team is not None:
        return await end_hand(game, finished_team)
    await show_table(game)
    await send_hand(game, game["turn"])
