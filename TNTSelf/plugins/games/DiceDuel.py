from TNTSelf import client
from TNTSelf.compat import Button
import random
import secrets
import time

__NAME__ = "Dice Duel"
__INFO__ = {
    "Help": "To Create Dice Duel Game And Play With Friends!",
    "Commands": {
        "{CMD}GMDice": {
            "Help": "To Play Dice Duel",
            "Note": "Two players roll two dice each; the higher total wins and a tie is rolled again."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**🎮 The New Dice Duel Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "startgame": "**🎲 Dice Duel Is Started!**\n\n{}\n\n**{STR} Each Player Must Roll:**",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "already": "🚫 You Already Rolled!",
    "win": "**🎲 Dice Duel Is Ended!**\n\n{}\n\n**🎉 Winner:** {}",
    "tie": "**🎲 Its A Tie!**\n\n{}\n\n**{STR} Roll Again:**",
}

KEY = "DICEDUEL_GAMES"
MAX_AGE = 6 * 3600
FACES = ["", "⚀", "⚁", "⚂", "⚃", "⚄", "⚅"]


def mention(user_id):
    return f"[{user_id}](tg://user?id={user_id})"


def load_games(event):
    games = event.user.DB.get_key(KEY) or {}
    limit = time.time() - MAX_AGE
    return {key: game for key, game in games.items() if game.get("created", time.time()) >= limit}


def save_games(event, games):
    event.user.DB.set_key(KEY, games)


def table(game):
    rows = []
    for pid in (game["player1"], game["player2"]):
        roll = game["rolls"].get(str(pid))
        shown = f"{FACES[roll[0]]} {FACES[roll[1]]} = **{sum(roll)}**" if roll else "⏳"
        rows.append(f"{mention(pid)} : {shown}")
    return "\n".join(rows)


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
    games[game_id] = {"player1": event.sender_id, "player2": None, "rolls": {}, "created": time.time()}
    save_games(event, games)
    buttons = [[Button.inline("• Join Game •", f"DiceJoin:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Dice Duel 🎲",
                                              text=client.getstrings(STRINGS)["creategame"], buttons=buttons)])


@client.Callback(data=r"DiceJoin\:(.*)", onlysubs=False)
async def joindice(event):
    game_id = event.data_match.group(1).decode("utf-8")
    games = load_games(event)
    game = games.get(game_id)
    if not game:
        return await event.edit(client.getstrings(STRINGS)["notgame"])
    if game["player2"] is not None:
        return await event.answer(client.getstrings(STRINGS)["notplayer"], alert=True)
    if event.sender_id == game["player1"]:
        return await event.answer(client.getstrings(STRINGS)["playself"], alert=True)
    game["player2"] = event.sender_id
    save_games(event, games)
    await event.edit(text=client.getstrings(STRINGS)["startgame"].format(table(game)), buttons=roll_buttons(game_id))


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
    game["rolls"][pid] = [random.randint(1, 6), random.randint(1, 6)]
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
    text = client.getstrings(STRINGS)["win"].format(table(game), mention(p1 if t1 > t2 else p2))
    games.pop(game_id, None)
    save_games(event, games)
    await event.edit(text=text)
