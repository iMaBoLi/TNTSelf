"""Hokm: four players in two teams. The table is in the group, each hand is in the bot's private chat."""
import random
import secrets
import time

from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button, markup
from TNTSelf.functions.strings import themed

__NAME__ = "Hokm"
client.HELP.update({__NAME__: {
    "Help": "To Play Hokm (4 Players, 2 Teams)!",
    "Commands": {
        "{CMD}GMHokm": {
            "Help": "To Create A Game",
            "Note": "Every Player Must Have Started The Bot; Cards Are Sent There As Buttons."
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
    lines = ["**֍ Hokm Game**", ""]
    for seat in range(4):
        who = name_of(game, seat) if seat < len(game["players"]) else "..."
        lines.append(f"{'Team 1' if seat % 2 == 0 else 'Team 2'} - {who}")
    lines += ["", "Every Player Must Have Started The Bot."]
    rows = [[button(game, f"Winning Score: {game['target']}", "opt")],
            [button(game, "Join / Leave", "join"), button(game, "Mix Teams", "mix")],
            [button(game, "Start", "start"), button(game, "Cancel", "cancel")]]
    return "\n".join(lines), rows


def table_view(game):
    trump = SUITS[game["trump"]] if game["trump"] is not None else "Being Chosen"
    lines = [f"**֍ Hokm · Hand {game['hand_no']}**", "",
             f"Hakem: {name_of(game, game['hakem'])}", f"Trump: {trump}",
             f"Tricks: Team 1 `{game['tricks'][0]}` - Team 2 `{game['tricks'][1]}`",
             f"Score (To {game['target']}): Team 1 `{game['score'][0]}` - Team 2 `{game['score'][1]}`", ""]
    for seat in range(4):
        played = next((card_name(c) for s, c in game["trick"] if s == seat), "")
        turn = "👈" if game["trump"] is not None and seat == game["turn"] else ""
        lines.append(f"{'1' if seat % 2 == 0 else '2'} | {name_of(game, seat)}: {played} {turn}")
    if game["last"]:
        lines += ["", game["last"]]
    rows = [[button(game, "My Hand", "mine"), button(game, "Send Cards Again", "resend")],
            [button(game, "Cancel Game", "cancel")]]
    return "\n".join(lines), rows


def hand_view(game, seat):
    hand = game["hands"][seat]
    cards = [button(game, card_name(c), "card", c) for c in hand]
    rows = [cards[i:i + 4] for i in range(0, len(cards), 4)]
    if game["trump"] is None:
        text = "Your First Cards:\n" + "  ".join(map(card_name, hand))
        rows = [[button(game, suit, "trump", i) for i, suit in enumerate(SUITS)]] if seat == game["hakem"] else []
        if rows:
            text += "\n\nYou Are The Hakem. Choose The Trump."
        return text, rows
    text = f"Trump: {SUITS[game['trump']]}"
    if game["trick"]:
        text += "\nOn The Table: " + "  ".join(f"{game['names'][game['players'][s]]} {card_name(c)}"
                                          for s, c in game["trick"])
    text += "\n\nIt Is Your Turn." if seat == game["turn"] else "\n\nWait For Your Turn."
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
        sent = await client.bot.send_message(uid, themed(text), reply_markup=markup(rows))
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
        return "No Game Has Been Recorded Yet."
    rows = sorted(stats.values(), key=lambda r: (-r["wins"], r["games"]))[:10]
    return "Top Hokm Players\n" + "\n".join(
        f"{i}. {r['name'][:12]}: {r['wins']} Wins Of {r['games']}" for i, r in enumerate(rows, 1))


async def end_hand(game, team):
    """Score a hand. Winning 7-0 (kot) is worth 2, or 3 against the hakem's team."""
    hakem_team = game["hakem"] % 2
    points = 1
    if game["tricks"][1 - team] == 0:
        points = 2 if team == hakem_team else 3
    game["score"][team] += points
    result = f"Team {team + 1} Won The Hand (+{points})."
    if game["score"][team] >= game["target"]:
        GAMES.pop(game["id"], None)
        save_result(game, team)
        winners = " And ".join(name_of(game, seat) for seat in (team, team + 2))
        return await show_table(game, (f"**֍ Hokm Is Over**\n\nWinners: {winners}\n"
                                       f"Result: `{game['score'][0]}` - `{game['score'][1]}`"
                                       + economy.result("Hokm", game["players"][team::2], game["players"][1 - team::2]), []))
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
    await event.edit(themed(top_text()))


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
        return await event.answer("This Game Is Over Or Was Not Found.", alert=True)
    if event.inline_message_id:
        game["message"] = event.inline_message_id
    host = uid == game["host"]

    if action == "cancel":
        if not host:
            return await event.answer("Only The Host Can Cancel.", alert=True)
        GAMES.pop(gid, None)
        return await event.edit("**֍ The Game Was Cancelled By The Host.**")

    if game["phase"] == "lobby":
        if action == "join":
            if host:
                return await event.answer("The Host Is Always In The Game.", alert=True)
            if uid in game["players"]:
                game["players"].remove(uid)
            elif len(game["players"]) >= 4:
                return await event.answer("The Game Is Full.", alert=True)
            else:
                game["players"].append(uid)
                game["names"][uid] = clean(getattr(event.from_user, "first_name", None) or "") or str(uid)
        elif action in ("opt", "mix", "start"):
            if not host:
                return await event.answer("Only The Host Can Do This.", alert=True)
            if action == "opt":
                game["target"] = TARGETS[(TARGETS.index(game["target"]) + 1) % len(TARGETS)]
            elif action == "mix":
                random.shuffle(game["players"])
            else:
                if len(game["players"]) != 4:
                    return await event.answer("4 Players Are Needed.", alert=True)
                game.update(phase="play", score=[0, 0], hand_no=0, hakem=random.randrange(4), last="")
                deal(game)
                await show_table(game)
                for seat in range(4):
                    await send_hand(game, seat)
                return
        else:
            return await event.answer()
        text, rows = lobby_view(game)
        return await event.edit(text=themed(text), buttons=rows)

    if uid not in game["players"]:
        return await event.answer("You Are Not In This Game.", alert=True)
    seat = game["players"].index(uid)

    if action == "mine":
        hand = "\n".join(" ".join(card_name(c) for c in game["hands"][seat] if c // 13 == suit)
                         for suit in range(4) if any(c // 13 == suit for c in game["hands"][seat]))
        return await event.answer(hand[:200] or "-", alert=True)
    if action == "resend":
        await send_hand(game, seat)
        return await event.answer("The Cards Were Sent In Private Of The Bot.")
    if action == "trump":
        if seat != game["hakem"] or game["trump"] is not None or arg > 3:
            return await event.answer("You Cannot Choose The Trump Now.", alert=True)
        game["trump"] = arg
        complete_deal(game)
        await event.answer(f"Trump: {SUITS[arg]}")
        await show_table(game)
        for other in range(4):
            await send_hand(game, other)
        return
    if action != "card":
        return await event.answer()

    if game["trump"] is None:
        return await event.answer("The Trump Is Not Chosen Yet.", alert=True)
    if seat != game["turn"]:
        return await event.answer("It Is Not Your Turn.", alert=True)
    hand = game["hands"][seat]
    if arg not in hand:
        return await event.answer("You Do Not Have This Card.", alert=True)
    if not legal(hand, game["trick"], arg):
        return await event.answer("You Must Follow The Lead Suit.", alert=True)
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
        game["last"] = ("Last Trick: " + "  ".join(card_name(c) for _, c in game["trick"])
                        + f" - Won By: {game['names'][game['players'][best]]}")
        game["trick"], game["turn"] = [], best
        if game["tricks"][team] >= 7:
            finished_team = team
            game["turn"] = -1
    await event.answer(card_name(arg))
    text, rows = hand_view(game, seat)
    await event.edit(text=themed(text), buttons=rows)
    if finished_team is not None:
        return await end_hand(game, finished_team)
    await show_table(game)
    await send_hand(game, game["turn"])
