from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Lobby
import random
import secrets
import time

__NAME__ = "Dice Duel"
__INFO__ = {
    "Help": "To Create Dice Duel Game And Play With Friends!",
    "Commands": {
        "{CMD}GMDice": {
            "Help": "To Play Dice Duel",
            "Note": "Before Starting The Host Sets The Number Of Dice, Dice Sides And Rounds (Best Of). Each Round Both Players Roll; The Higher Total Wins The Round And A Tie Is Rolled Again. First To Win The Majority Of Rounds Wins."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**֍ The New Dice Duel Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "startgame": "**֍ Dice Duel Is Started!**\n\n{}\n\n**{STR} Each Player Must Roll:**",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "already": "🚫 You Already Rolled!",
    "win": "**֍ Dice Duel Is Ended!**\n\n{}\n\n**֍ Winner:** {}",
    "tie": "**֍ Its A Tie!**\n\n{}\n\n**{STR} Roll Again:**",
}

KEY = "DICEDUEL_GAMES"
MAX_AGE = 6 * 3600
FACES = ["", "⚀", "⚁", "⚂", "⚃", "⚄", "⚅"]


def mention(user_id):
    return f"[{user_id}](tg://user?id={user_id})"


def load_games(event):
    games = client.DB.get_key(KEY) or {}
    limit = time.time() - MAX_AGE
    return {key: game for key, game in games.items() if game.get("created", time.time()) >= limit}


def save_games(event, games):
    client.DB.set_key(KEY, games)


def show_roll(game, roll):
    if int(game["settings"]["sides"]) == 6:
        return " ".join(FACES[n] for n in roll) + f" = **{sum(roll)}**"
    return " + ".join(str(n) for n in roll) + f" = **{sum(roll)}**"


def table(game):
    rows = []
    for pid in (game["player1"], game["player2"]):
        roll = game["rolls"].get(str(pid))
        shown = show_roll(game, roll) if roll else "⏳"
        rows.append(f"{mention(pid)} : {shown}   🏆 `{game['wins'][str(pid)]}`")
    need = int(game["settings"]["rounds"]) // 2 + 1
    return f"**֍ Round {game['round']}** · Best Of `{game['settings']['rounds']}` · First To `{need}`\n\n" + "\n".join(rows)


def roll_buttons(game_id):
    return [[Button.inline("🎲 Roll", f"DiceRoll:{game_id}")]]


@client.Command(command="GMDice")
async def dicegame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "DiceGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="DiceGAME")
async def inlinedice(event):
    game_id = secrets.token_hex(nbytes=5)
    games = load_games(event)
    games[game_id] = LOBBY.new(event, {"rolls": {}, "wins": {}, "round": 1})
    save_games(event, games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - Dice Duel 🎲")])


async def startdice(event, games, game_id, game):
    game["wins"] = {str(game["player1"]): 0, str(game["player2"]): 0}
    save_games(event, games)
    await event.edit(text=client.getstrings(STRINGS)["startgame"].format(table(game)), buttons=roll_buttons(game_id))


LOBBY = Lobby("Dice", "Dice Duel", "🎲", [
    ("dice", "Dice Per Roll", [2, 1, 3, 4, 5]),
    ("sides", "Dice Sides", [6, 4, 8, 10, 12, 20]),
    ("rounds", "Rounds (Best Of)", [1, 3, 5, 7, 9]),
], lambda: load_games(None), lambda games: save_games(None, games), startdice)


@client.Callback(data=r"DiceRoll\:(.*)", onlysubs=False)
async def rolldice(event):
    game_id = event.data_match.group(1).decode("utf-8")
    games = load_games(event)
    game = games.get(game_id)
    if not game:
        return await event.edit(client.getstrings(STRINGS)["notgame"])
    pid = str(event.sender_id)
    if pid not in (str(game["player1"]), str(game["player2"])):
        return await event.answer(client.getstrings(STRINGS)["notplayer"], alert=True)
    if pid in game["rolls"]:
        return await event.answer(client.getstrings(STRINGS)["already"], alert=True)
    game["rolls"][pid] = [random.randint(1, int(game["settings"]["sides"])) for _ in range(int(game["settings"]["dice"]))]
    if len(game["rolls"]) < 2:
        save_games(event, games)
        return await event.edit(text=client.getstrings(STRINGS)["startgame"].format(table(game)),
                                buttons=roll_buttons(game_id))
    p1, p2 = str(game["player1"]), str(game["player2"])
    t1, t2 = sum(game["rolls"][p1]), sum(game["rolls"][p2])
    if t1 == t2:
        text = client.getstrings(STRINGS)["tie"].format(table(game))
        game["rolls"] = {}
        save_games(event, games)
        return await event.edit(text=text, buttons=roll_buttons(game_id))
    winner = p1 if t1 > t2 else p2
    game["wins"][winner] += 1
    need = int(game["settings"]["rounds"]) // 2 + 1
    if game["wins"][winner] >= need:
        text = client.getstrings(STRINGS)["win"].format(table(game), mention(winner))
        games.pop(game_id, None)
        save_games(event, games)
        return await event.edit(text=text + economy.duel(game, winner, "Dice Duel"))
    text = f"**֍ {mention(winner)} Won Round {game['round']}!**\n\n{table(game)}\n\n**{client.STR} Next Round, Roll:**"
    game["round"] += 1
    game["rolls"] = {}
    save_games(event, games)
    await event.edit(text=text, buttons=roll_buttons(game_id))
