from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Lobby
import secrets
import time
from TNTSelf.functions.strings import themed

__NAME__ = "RPS"
__INFO__ = {
    "Help": "To Create Rock Paper Scissors Game And Play With Friends!",
    "Commands": {
        "{CMD}GMRPS": {
            "Help": "To Play Rock Paper Scissors",
            "Note": "Before Starting The Host Sets The Rounds (Best Of) And Whether The Extra Lizard And Spock Moves Are Enabled. Both Players Pick In Secret Each Round."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**֍ The New Rock Paper Scissors Game Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "startgame": "**֍ Rock Paper Scissors Is Started!**\n\n**{STR} Players:** {} ✖ {}\n\n**{STR} Both Players Choose Now:**\n{}",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "picked": "✅ You Picked {}",
    "already": "🚫 You Already Picked!",
    "win": "**{STR} Rock Paper Scissors Is Ended!**\n\n{} : {}\n{} : {}\n\n**֍ Winner:** {}",
    "draw": "**{STR} Rock Paper Scissors Is Ended!**\n\n{} : {}\n{} : {}\n\n**֍ Its A Draw!**",
}

KEY = "RPS_GAMES"
MAX_AGE = 6 * 3600
NAMES = {"r": "🪨 Rock", "p": "📄 Paper", "s": "✂️ Scissors", "l": "🦎 Lizard", "k": "🖖 Spock"}
BEATS = {"r": ["s", "l"], "p": ["r", "k"], "s": ["p", "l"], "l": ["p", "k"], "k": ["r", "s"]}
BASIC = ("r", "p", "s")


def moves(game):
    return list(NAMES) if game["settings"]["mode"] == "Lizard-Spock" else list(BASIC)


def mention(user_id):
    return f"[{user_id}](tg://user?id={user_id})"


def load_games(event):
    games = client.DB.get_key(KEY) or {}
    limit = time.time() - MAX_AGE
    return {key: game for key, game in games.items() if game.get("created", time.time()) >= limit}


def save_games(event, games):
    client.DB.set_key(KEY, games)


def pick_buttons(game_id, game):
    buttons = [Button.inline(NAMES[key], f"RPSPick:{game_id}:{key}") for key in moves(game)]
    return [buttons[:3], buttons[3:]] if len(buttons) > 3 else [buttons]


def beats(a, b):
    return b in BEATS[a]


def need(game):
    return int(game["settings"]["rounds"]) // 2 + 1


def status(game):
    rows = [f"**֍ Round {game['round']}** · Best Of `{game['settings']['rounds']}`"]
    for pid in (game["player1"], game["player2"]):
        rows.append(f"{mention(pid)} : " + ("✅" if str(pid) in game["picks"] else "⏳") + f"   🏆 `{game['wins'][str(pid)]}`")
    return "\n".join(rows)


@client.Command(command="GMRPS")
async def rpsgame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "RPSGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="RPSGAME")
async def inlinerps(event):
    game_id = secrets.token_hex(nbytes=5)
    games = load_games(event)
    games[game_id] = LOBBY.new(event, {"picks": {}, "wins": {}, "round": 1})
    save_games(event, games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - Rock Paper Scissors 🎮")])


def board_text(game):
    return client.getstrings(STRINGS)["startgame"].format(mention(game["player1"]), mention(game["player2"]), status(game))


async def startrps(event, games, game_id, game):
    game["wins"] = {str(game["player1"]): 0, str(game["player2"]): 0}
    save_games(event, games)
    await event.edit(text=board_text(game), buttons=pick_buttons(game_id, game))


LOBBY = Lobby("RPS", "Rock Paper Scissors", "🎮", [
    ("rounds", "Rounds (Best Of)", [1, 3, 5, 7, 9]),
    ("mode", "Mode", ["Classic", "Lizard-Spock"]),
], lambda: load_games(None), lambda games: save_games(None, games), startrps)


@client.Callback(data=r"RPSPick\:(.*)\:(r|p|s|l|k)", onlysubs=False)
async def pickrps(event):
    game_id = event.data_match.group(1).decode("utf-8")
    choice = event.data_match.group(2).decode("utf-8")
    games = load_games(event)
    game = games.get(game_id)
    if not game:
        return await event.edit(client.getstrings(STRINGS)["notgame"])
    pid = str(event.sender_id)
    if pid not in (str(game["player1"]), str(game["player2"])):
        return await event.answer(client.getstrings(STRINGS)["notplayer"], alert=True)
    if pid in game["picks"]:
        return await event.answer(client.getstrings(STRINGS)["already"], alert=True)
    if choice not in moves(game):
        return await event.answer("🚫", alert=True)
    game["picks"][pid] = choice
    if len(game["picks"]) < 2:
        save_games(event, games)
        await event.answer(client.getstrings(STRINGS)["picked"].format(NAMES[choice]), alert=True)
        return await event.edit(text=board_text(game), buttons=pick_buttons(game_id, game))
    p1, p2 = str(game["player1"]), str(game["player2"])
    c1, c2 = game["picks"][p1], game["picks"][p2]
    args = (mention(p1), NAMES[c1], mention(p2), NAMES[c2])
    if c1 != c2:
        game["wins"][p1 if beats(c1, c2) else p2] += 1
    leader = max((p1, p2), key=lambda p: game["wins"][p])
    if game["wins"][leader] >= need(game):
        games.pop(game_id, None)
        save_games(event, games)
        text = client.getstrings(STRINGS)["win"].format(*args, mention(leader))
        return await event.edit(text=themed(text) + economy.duel(game, leader, "Rock Paper Scissors"))
    last = "**֍ Draw!**" if c1 == c2 else f"**֍ Round Winner:** {mention(p1 if beats(c1, c2) else p2)}"
    text = f"{mention(p1)} : {NAMES[c1]}\n{mention(p2)} : {NAMES[c2]}\n\n{last}\n\n"
    game["round"] += 1
    game["picks"] = {}
    save_games(event, games)
    await event.edit(text=themed(text + board_text(game)), buttons=pick_buttons(game_id, game))
