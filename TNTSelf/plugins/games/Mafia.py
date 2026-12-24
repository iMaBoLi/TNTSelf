"""Mafia: the manager bot is the narrator. Night actions in private, day voting in the group."""
import asyncio
import random
import secrets
import time
from collections import Counter

from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button, markup
from TNTSelf.functions.strings import themed

__NAME__ = "Mafia"
client.HELP.update({__NAME__: {
    "Help": "To Play Mafia (5 To 12 Players)!",
    "Commands": {
        "{CMD}GMMafia": {
            "Help": "To Create A Game",
            "Note": "Every Player Must Have Started The Bot; Roles And Night Actions Are Sent There."
        }
    },
}})

MIN_PLAYERS, MAX_PLAYERS = 5, 12
NIGHT_TIME, VOTE_TIME = 60, 60
DAY_TIMES = [120, 180, 60]
ROLES = {
    "godfather": ("Godfather", "You Are Part Of The Mafia. The Detective Sees You As Innocent. Choose The Target At Night."),
    "mafia": ("Mafia", "Choose The Target With Your Teammates At Night."),
    "doctor": ("Doctor", "Save One Person Every Night. Not The Same Person Two Nights In A Row."),
    "detective": ("Detective", "Check One Person Every Night."),
    "citizen": ("Citizen", "Find The Mafia During The Day And Vote."),
}
EVIL = ("godfather", "mafia")
GAMES = {}
TASKS = set()  # running timers, referenced so they are not garbage collected


def clean(name):
    for char in "*_`[]|~":
        name = name.replace(char, "")
    return " ".join(name.split())[:20]


def name_of(game, uid):
    return f"[{game['names'][uid]}](tg://user?id={uid})"


def button(game, label, action, arg=0):
    return Button.inline(label, data=f"Mf:{game['id']}:{action}:{arg}:{game['turn']}")


def make_roles(count):
    mafia = max(1, count // 3 if count < 10 else 3)
    roles = ["godfather"] + ["mafia"] * (mafia - 1) + ["doctor", "detective"]
    roles += ["citizen"] * (count - len(roles))
    random.shuffle(roles)
    return roles


def winner(game):
    evil = sum(game["roles"][u] in EVIL for u in game["alive"])
    if not evil:
        return "Citizens"
    if evil >= len(game["alive"]) - evil:
        return "Mafia"
    return None


def target_rows(game, action, targets):
    seats = list(game["names"])
    items = [button(game, game["names"][u], action, seats.index(u)) for u in targets]
    return [items[i:i + 2] for i in range(0, len(items), 2)]


# ------------------------------------------------------------------ views
def lobby_view(game):
    lines = ["**֍ Mafia Game**", "", f"Players ({len(game['names'])}/{MAX_PLAYERS}):"]
    lines += [f"▪️ {name_of(game, uid)}" for uid in game["names"]]
    lines += ["", f"At Least {MIN_PLAYERS} Players. Every Player Must Have Started The Bot."]
    rows = [[button(game, f"Day Time: {game['day_time']} Seconds", "opt")],
            [button(game, "Join / Leave", "join"), button(game, "Start", "start")],
            [button(game, "Cancel", "cancel")]]
    return "\n".join(lines), rows


def play_view(game):
    title = {"night": "🌙 Night", "day": "☀️ Day", "vote": "🗳 Voting"}[game["phase"]]
    lines = [f"**֍ {title} {game['day']}**", ""]
    if game["news"]:
        lines += [game["news"], ""]
    lines.append("**֍ Alive:**")
    lines += [f"▪️ {name_of(game, u)}" for u in game["alive"]]
    dead = [u for u in game["names"] if u not in game["alive"]]
    if dead:
        lines += ["", "**֍ Out:**"]
        lines += [f"▫️ {game['names'][u]} ({ROLES[game['roles'][u]][0]})" for u in dead]
    rows = [[button(game, "My Role", "role")]]
    if game["phase"] == "night":
        lines += ["", f"Players With Roles Choose In Private Of The Bot ({NIGHT_TIME} Seconds)."]
    elif game["phase"] == "day":
        lines += ["", f"Discuss. Voting Starts In {game['day_time']} Seconds."]
        rows[0].append(button(game, "Start Voting", "tovote"))
    else:
        counts = Counter(game["votes"].values())
        lines += ["", f"Vote ({len(game['votes'])}/{len(game['alive'])}, {VOTE_TIME} Seconds):"]
        seats = list(game["names"])
        items = [button(game, f"{game['names'][u]} ({counts[u]})", "vote", seats.index(u)) for u in game["alive"]]
        rows += [items[i:i + 2] for i in range(0, len(items), 2)]
        rows.append([button(game, f"Abstain ({counts[0]})", "vote", 99)])
    rows.append([button(game, "Cancel Game", "cancel")])
    return "\n".join(lines), rows


# ------------------------------------------------------------------ messaging
async def dm(uid, text, rows=None):
    try:
        await client.bot.send_message(uid, themed(text), reply_markup=markup(rows))
    except Exception:
        client.LOGS.debug("Could not message a Mafia player", exc_info=True)


async def show(game, view=None):
    text, rows = view or play_view(game)
    try:
        await client.bot.edit_inline_text(game["message"], text, reply_markup=markup(rows))
    except Exception:
        client.LOGS.debug("Mafia message edit failed", exc_info=True)


# ------------------------------------------------------------------ flow
def set_phase(game, phase, seconds):
    """Switch phase and arm its timer. ``turn`` invalidates old timers and buttons."""
    game["phase"] = phase
    game["turn"] += 1
    turn = game["turn"]

    async def timer():
        await asyncio.sleep(seconds)
        if GAMES.get(game["id"]) is game and game["turn"] == turn:
            await {"night": end_night, "day": start_vote, "vote": end_vote}[phase](game)
    task = asyncio.create_task(timer())
    TASKS.add(task)
    task.add_done_callback(TASKS.discard)


async def start_night(game):
    game["day"] += 1
    game.update(kills={}, save=None, checked=False, votes={})
    set_phase(game, "night", NIGHT_TIME)
    turn = game["turn"]
    await show(game)
    for uid in list(game["alive"]):
        if game["turn"] != turn:
            return
        role = game["roles"][uid]
        if role in EVIL:
            targets = [u for u in game["alive"] if game["roles"][u] not in EVIL]
            await dm(uid, f"Night {game['day']}: Choose The Target.", target_rows(game, "kill", targets))
        elif role == "doctor":
            targets = [u for u in game["alive"] if u != game["last_save"]]
            await dm(uid, f"Night {game['day']}: Who Do You Save?", target_rows(game, "save", targets))
        elif role == "detective":
            targets = [u for u in game["alive"] if u != uid]
            await dm(uid, f"Night {game['day']}: Who Do You Check?", target_rows(game, "check", targets))


def night_done(game):
    roles = [game["roles"][u] for u in game["alive"]]
    return (len(game["kills"]) >= sum(r in EVIL for r in roles)
            and (game["save"] is not None or "doctor" not in roles)
            and (game["checked"] or "detective" not in roles))


async def finish(game, team):
    GAMES.pop(game["id"], None)
    lines = [f"**֍ Winner: {team}**", "", game["news"], ""]
    lines += [f"{'▪️' if u in game['alive'] else '▫️'} {name_of(game, u)}: {ROLES[game['roles'][u]][0]}"
              for u in game["names"]]
    won = [u for u in game["names"] if (game["roles"][u] in EVIL) == (team == "Mafia")]
    coins = economy.result("Mafia", won, [u for u in game["names"] if u not in won])
    await show(game, ("\n".join(lines) + coins, []))


async def announce(game):
    for uid in list(game["names"]):
        await dm(uid, game["news"])


async def end_night(game):
    if game["phase"] != "night":
        return
    game["phase"] = "resolving"
    victim = None
    if game["kills"]:
        counts = Counter(game["kills"].values())
        best = max(counts.values())
        victim = random.choice([u for u, c in counts.items() if c == best])
    game["last_save"] = game["save"]
    if victim and victim != game["save"]:
        game["alive"].remove(victim)
        game["news"] = f"Last Night {game['names'][victim]} Was Killed. Role: {ROLES[game['roles'][victim]][0]}"
    else:
        game["news"] = "Nobody Was Killed Last Night."
    team = winner(game)
    if team:
        return await finish(game, team)
    set_phase(game, "day", int(game["day_time"]))
    await show(game)
    await announce(game)


async def start_vote(game):
    if game["phase"] != "day":
        return
    game["votes"] = {}
    set_phase(game, "vote", VOTE_TIME)
    await show(game)


async def end_vote(game):
    if game["phase"] != "vote":
        return
    game["phase"] = "resolving"
    ranked = Counter(game["votes"].values()).most_common()
    out = None
    if ranked and ranked[0][0] and (len(ranked) == 1 or ranked[0][1] > ranked[1][1]):
        out = ranked[0][0]
    if out:
        game["alive"].remove(out)
        game["news"] = f"{game['names'][out]} Was Voted Out By The Town. Role: {ROLES[game['roles'][out]][0]}"
    else:
        game["news"] = "The Vote Had No Result And Nobody Was Removed."
    team = winner(game)
    if team:
        return await finish(game, team)
    await announce(game)
    await start_night(game)


# ------------------------------------------------------------------ handlers
@client.Command(command="GMMafia")
async def mafiagame(event):
    await event.edit(client.STRINGS["wait"])
    result = await event.client.inline_query(client.bot.me.username, "MafiaGAME")
    await result[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="^MafiaGAME$")
async def inlinemafia(event):
    for gid, old in list(GAMES.items()):
        if time.time() - old["created"] > 6 * 3600:
            GAMES.pop(gid)
    gid, uid = secrets.token_hex(4), event.sender_id
    first = clean(getattr(event.from_user, "first_name", None) or "") or str(uid)
    game = {"id": gid, "host": uid, "names": {uid: first}, "phase": "lobby", "turn": 0, "day": 0,
            "day_time": DAY_TIMES[0], "news": "", "last_save": None, "created": time.time()}
    GAMES[gid] = game
    text, rows = lobby_view(game)
    await event.answer([event.builder.article("TNTSelf - Mafia 🎭", text=text, buttons=rows)], cache_time=0)


@client.Callback(data=r"^Mf:([0-9a-f]+):([a-z]+):(\d+):(\d+)$", onlysubs=False)
async def mafiacallback(event):
    gid = event.data_match.group(1).decode("utf-8")
    action = event.data_match.group(2).decode("utf-8")
    arg, turn = int(event.data_match.group(3)), int(event.data_match.group(4))
    game, uid = GAMES.get(gid), event.sender_id
    if not game:
        return await event.answer("This Game Is Over Or Was Not Found.", alert=True)
    if event.inline_message_id:
        game["message"] = event.inline_message_id
    host, phase = uid == game["host"], game["phase"]

    if action == "cancel":
        if not host:
            return await event.answer("Only The Host Can Cancel.", alert=True)
        GAMES.pop(gid, None)
        return await event.edit("**֍ The Game Was Cancelled By The Host.**")

    if phase == "lobby":
        if action == "join":
            if host:
                return await event.answer("The Host Is Always In The Game.", alert=True)
            if uid in game["names"]:
                game["names"].pop(uid)
            elif len(game["names"]) >= MAX_PLAYERS:
                return await event.answer("The Game Is Full.", alert=True)
            else:
                game["names"][uid] = clean(getattr(event.from_user, "first_name", None) or "") or str(uid)
        elif action == "opt":
            if not host:
                return await event.answer("Only The Host Can Do This.", alert=True)
            game["day_time"] = DAY_TIMES[(DAY_TIMES.index(game["day_time"]) + 1) % len(DAY_TIMES)]
        elif action == "start":
            if not host:
                return await event.answer("Only The Host Can Start.", alert=True)
            if len(game["names"]) < MIN_PLAYERS:
                return await event.answer(f"At Least {MIN_PLAYERS} Players Are Needed.", alert=True)
            game["roles"] = dict(zip(game["names"], make_roles(len(game["names"]))))
            game["alive"] = list(game["names"])
            game["phase"] = "resolving"
            team = [game["names"][u] for u, r in game["roles"].items() if r in EVIL]
            for player, role in game["roles"].items():
                text = f"Your Role: {ROLES[role][0]}\n{ROLES[role][1]}"
                if role in EVIL:
                    text += "\nMafia Team: " + ", ".join(team)
                await dm(player, text)
            return await start_night(game)
        else:
            return await event.answer()
        text, rows = lobby_view(game)
        return await event.edit(text=themed(text), buttons=rows)

    if uid not in game["names"]:
        return await event.answer("You Are Not In This Game.", alert=True)
    if action == "role":
        role = game["roles"][uid]
        return await event.answer(f"{ROLES[role][0]}\n{ROLES[role][1]}"[:200], alert=True)
    if uid not in game["alive"]:
        return await event.answer("You Are Out Of The Game.", alert=True)
    if turn != game["turn"]:
        return await event.answer("This Button Has Expired.", alert=True)

    seats = list(game["names"])
    target = seats[arg] if arg < len(seats) else 0
    if target and target not in game["alive"]:
        return await event.answer("This Player Is Not In The Game.", alert=True)

    if phase == "night":
        role = game["roles"][uid]
        if action == "kill" and role in EVIL and target and game["roles"][target] not in EVIL:
            game["kills"][uid] = target
            await event.answer(f"Target: {game['names'][target]}")
        elif action == "save" and role == "doctor" and target and target != game["last_save"]:
            game["save"] = target
            await event.answer(f"Saved: {game['names'][target]}")
        elif action == "check" and role == "detective" and target:
            if game["checked"]:
                return await event.answer("You Already Checked Tonight.", alert=True)
            game["checked"] = True
            result = "Is Mafia" if game["roles"][target] == "mafia" else "Is Not Mafia"
            await event.answer(f"{game['names'][target]} {result}.", alert=True)
        else:
            return await event.answer()
        if night_done(game):
            await end_night(game)
        return
    if phase == "day" and action == "tovote":
        if not host:
            return await event.answer("Only The Host Can Do This.", alert=True)
        return await start_vote(game)
    if phase == "vote" and action == "vote":
        game["votes"][uid] = target
        await event.answer("Your Vote Was Saved.")
        if len(game["votes"]) >= len(game["alive"]):
            return await end_vote(game)
        return await show(game)
    await event.answer()
