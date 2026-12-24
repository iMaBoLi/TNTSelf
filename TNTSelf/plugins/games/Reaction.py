from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Lobby
import asyncio
import random
import secrets
import time

__NAME__ = "Reaction Race"
__INFO__ = {
    "Help": "To Create Reaction Race Game And Play With Friends!",
    "Commands": {
        "{CMD}GMReact": {
            "Help": "To Play Reaction Race",
            "Note": "Before Starting The Host Sets The Rounds (Best Of) And The Random Wait Range. After The Wait A Button Turns Green; The First Player To Press It Wins The Round. Pressing Early Loses The Round."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**֍ The New Reaction Race Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "wait": "**֍ Reaction Race Is Started!**\n\n{} ✖ {}\n\n**{STR} Wait For The Green Button . . .**",
    "go": "**֍ GO!**\n\n{} ✖ {}\n\n**{STR} Press The Green Button Now!**",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "toosoon": "**֍ Reaction Race Is Ended!**\n\n{} Pressed Too Soon!\n\n**֍ Winner:** {}",
    "win": "**֍ Reaction Race Is Ended!**\n\n**֍ Winner:** {}\n**{STR} Time:** `{}` ms",
}

KEY = "REACT_GAMES"
MAX_AGE = 3600


def mention(user_id):
    return f"[{user_id}](tg://user?id={user_id})"


def load_games(event):
    games = client.DB.get_key(KEY) or {}
    limit = time.time() - MAX_AGE
    return {key: game for key, game in games.items() if game.get("created", time.time()) >= limit}


def save_games(event, games):
    client.DB.set_key(KEY, games)


@client.Command(command="GMReact")
async def reactgame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "ReactGAME")
    await res[0].click(event.chat_id)
    await event.delete()


def names_of(game):
    return mention(game["player1"]), mention(game["player2"])


def scoreline(game):
    p1, p2 = str(game["player1"]), str(game["player2"])
    return (f"**֍ Round {game['round']}** · Best Of `{game['settings']['rounds']}`\n"
            f"{mention(p1)} : `{game['wins'][p1]}`   |   {mention(p2)} : `{game['wins'][p2]}`")


@client.Inline(pattern="ReactGAME")
async def inlinereact(event):
    game_id = secrets.token_hex(nbytes=5)
    games = load_games(event)
    games[game_id] = LOBBY.new(event, {"state": "new", "wins": {}, "round": 1})
    save_games(event, games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - Reaction Race ⚡")])


async def begin_round(event, game_id, game):
    game["state"] = "wait"
    game["token"] = secrets.token_hex(3)
    text = client.getstrings(STRINGS)["wait"].format(*names_of(game)) + "\n\n" + scoreline(game)
    buttons = [[Button.inline("🔴", f"ReactPress:{game_id}")]]
    await event.edit(text=text, buttons=buttons)
    asyncio.create_task(_turn_green(event, game_id, game["token"]))


async def startreact(event, games, game_id, game):
    game["wins"] = {str(game["player1"]): 0, str(game["player2"]): 0}
    await begin_round(event, game_id, game)
    save_games(event, games)


LOBBY = Lobby("React", "Reaction Race", "⚡", [
    ("rounds", "Rounds (Best Of)", [1, 3, 5, 7, 9]),
    ("mindelay", "Min Wait (s)", [2, 1, 3, 4, 5]),
    ("maxdelay", "Max Wait (s)", [6, 3, 4, 8, 10, 15]),
], lambda: load_games(None), lambda games: save_games(None, games), startreact)


async def _turn_green(event, game_id, token):
    games = load_games(event)
    game = games.get(game_id)
    if not game:
        return
    low = float(game["settings"]["mindelay"])
    high = max(low, float(game["settings"]["maxdelay"]))
    await asyncio.sleep(random.uniform(low, high))
    games = load_games(event)
    game = games.get(game_id)
    if not game or game["state"] != "wait" or game.get("token") != token:
        return
    game["state"] = "go"
    game["gotime"] = time.time()
    save_games(event, games)
    buttons = [[Button.inline("🟢 PRESS!", f"ReactPress:{game_id}")]]
    try:
        text = client.getstrings(STRINGS)["go"].format(*names_of(game)) + "\n\n" + scoreline(game)
        await event.edit(text=text, buttons=buttons)
    except Exception:
        pass


@client.Callback(data=r"ReactPress\:(.*)", onlysubs=False)
async def pressreact(event):
    game_id = event.data_match.group(1).decode("utf-8")
    games = load_games(event)
    game = games.get(game_id)
    if not game:
        return await event.edit(client.getstrings(STRINGS)["notgame"])
    pid = str(event.sender_id)
    p1, p2 = str(game["player1"]), str(game["player2"])
    if pid not in (p1, p2):
        return await event.answer(client.getstrings(STRINGS)["notplayer"], alert=True)
    other = p2 if pid == p1 else p1
    state = game["state"]
    if state not in ("wait", "go"):
        return await event.answer("🚫", alert=False)
    winner = other if state == "wait" else pid
    if state == "wait":
        note = f"**֍ {mention(pid)} Pressed Too Soon!**"
    else:
        ms = int((time.time() - game["gotime"]) * 1000)
        note = f"**֍ {mention(pid)} Was First!** `{ms}` ms"
    game["wins"][winner] += 1
    need = int(game["settings"]["rounds"]) // 2 + 1
    if game["wins"][winner] >= need:
        games.pop(game_id, None)
        save_games(event, games)
        text = f"{note}\n\n**֍ Reaction Race Is Ended!**\n\n{scoreline(game)}\n\n**֍ Winner:** {mention(winner)}"
        return await event.edit(text=text + economy.duel(game, winner, "Reaction Race"))
    game["round"] += 1
    game["state"] = "between"
    save_games(event, games)
    await event.edit(text=f"{note}\n\n{scoreline(game)}",
                     buttons=[[Button.inline("▶️ Next Round", f"ReactNext:{game_id}")]])


@client.Callback(data=r"ReactNext\:(.*)", onlysubs=False)
async def nextreact(event):
    game_id = event.data_match.group(1).decode("utf-8")
    games = load_games(event)
    game = games.get(game_id)
    if not game:
        return await event.edit(client.getstrings(STRINGS)["notgame"])
    if str(event.sender_id) not in (str(game["player1"]), str(game["player2"])):
        return await event.answer(client.getstrings(STRINGS)["notplayer"], alert=True)
    if game["state"] != "between":
        return await event.answer("🚫", alert=False)
    await begin_round(event, game_id, game)
    save_games(event, games)
