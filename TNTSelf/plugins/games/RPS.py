from TNTSelf import client
from TNTSelf.compat import Button
import secrets
import time

__NAME__ = "RPS"
__INFO__ = {
    "Help": "To Create Rock Paper Scissors Game And Play With Friends!",
    "Commands": {
        "{CMD}GMRPS": {
            "Help": "To Play Rock Paper Scissors",
            "Note": "Two players pick secretly; the result is revealed when both have chosen."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**🎮 The New Rock Paper Scissors Game Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "startgame": "**🎮 Rock Paper Scissors Is Started!**\n\n**{STR} Players:** {} ✖ {}\n\n**{STR} Both Players Choose Now:**\n{}",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "picked": "✅ You Picked {}",
    "already": "🚫 You Already Picked!",
    "win": "**{STR} Rock Paper Scissors Is Ended!**\n\n{} : {}\n{} : {}\n\n**🎉 Winner:** {}",
    "draw": "**{STR} Rock Paper Scissors Is Ended!**\n\n{} : {}\n{} : {}\n\n**⚖️ Its A Draw!**",
}

KEY = "RPS_GAMES"
MAX_AGE = 6 * 3600
NAMES = {"r": "🪨 Rock", "p": "📄 Paper", "s": "✂️ Scissors"}
BEATS = {"r": "s", "p": "r", "s": "p"}


def mention(user_id):
    return f"[{user_id}](tg://user?id={user_id})"


def load_games(event):
    games = event.user.DB.get_key(KEY) or {}
    limit = time.time() - MAX_AGE
    return {key: game for key, game in games.items() if game.get("created", time.time()) >= limit}


def save_games(event, games):
    event.user.DB.set_key(KEY, games)


def pick_buttons(game_id):
    return [[Button.inline(label, f"RPSPick:{game_id}:{key}") for key, label in NAMES.items()]]


def status(game):
    rows = []
    for pid in (game["player1"], game["player2"]):
        rows.append(f"{mention(pid)} : " + ("✅" if str(pid) in game["picks"] else "⏳"))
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
    games[game_id] = {"player1": event.sender_id, "player2": None, "picks": {}, "created": time.time()}
    save_games(event, games)
    buttons = [[Button.inline("• Join Game •", f"RPSJoin:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Rock Paper Scissors 🎮",
                                              text=client.getstrings(STRINGS)["creategame"], buttons=buttons)])


@client.Callback(data=r"RPSJoin\:(.*)", onlysubs=False)
async def joinrps(event):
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
    text = client.getstrings(STRINGS)["startgame"].format(mention(game["player1"]), mention(game["player2"]), status(game))
    await event.edit(text=text, buttons=pick_buttons(game_id))


@client.Callback(data=r"RPSPick\:(.*)\:(r|p|s)", onlysubs=False)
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
    game["picks"][pid] = choice
    if len(game["picks"]) < 2:
        save_games(event, games)
        await event.answer(client.getstrings(STRINGS)["picked"].format(NAMES[choice]), alert=True)
        text = client.getstrings(STRINGS)["startgame"].format(mention(game["player1"]), mention(game["player2"]), status(game))
        return await event.edit(text=text, buttons=pick_buttons(game_id))
    p1, p2 = str(game["player1"]), str(game["player2"])
    c1, c2 = game["picks"][p1], game["picks"][p2]
    games.pop(game_id, None)
    save_games(event, games)
    args = (mention(p1), NAMES[c1], mention(p2), NAMES[c2])
    if c1 == c2:
        text = client.getstrings(STRINGS)["draw"].format(*args)
    else:
        winner = p1 if BEATS[c1] == c2 else p2
        text = client.getstrings(STRINGS)["win"].format(*args, mention(winner))
    await event.edit(text=text)
