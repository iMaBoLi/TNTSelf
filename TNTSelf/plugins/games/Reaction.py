from TNTSelf import client
from TNTSelf.compat import Button
import asyncio
import random
import secrets
import time

__NAME__ = "Reaction"
__INFO__ = {
    "Help": "To Create Reaction Race Game And Play With Friends!",
    "Commands": {
        "{CMD}GMReact": {
            "Help": "To Play Reaction Race",
            "Note": "After a random delay a button turns green; the first player to press it wins."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**🎮 The New Reaction Race Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "wait": "**⚡ Reaction Race Is Started!**\n\n{} ✖ {}\n\n**{STR} Wait For The Green Button . . .**",
    "go": "**⚡ GO!**\n\n{} ✖ {}\n\n**{STR} Press The Green Button Now!**",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "toosoon": "**⚡ Reaction Race Is Ended!**\n\n{} Pressed Too Soon!\n\n**🎉 Winner:** {}",
    "win": "**⚡ Reaction Race Is Ended!**\n\n**🎉 Winner:** {}\n**{STR} Time:** `{}` ms",
}

KEY = "REACT_GAMES"
MAX_AGE = 3600


def mention(user_id):
    return f"[{user_id}](tg://user?id={user_id})"


def load_games(event):
    games = event.user.DB.get_key(KEY) or {}
    limit = time.time() - MAX_AGE
    return {key: game for key, game in games.items() if game.get("created", time.time()) >= limit}


def save_games(event, games):
    event.user.DB.set_key(KEY, games)


@client.Command(command="GMReact")
async def reactgame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "ReactGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="ReactGAME")
async def inlinereact(event):
    game_id = secrets.token_hex(nbytes=5)
    games = load_games(event)
    games[game_id] = {"player1": event.sender_id, "player2": None, "state": "new", "created": time.time()}
    save_games(event, games)
    buttons = [[Button.inline("• Join Game •", f"ReactJoin:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Reaction Race ⚡",
                                              text=client.getstrings(STRINGS)["creategame"], buttons=buttons)])


@client.Callback(data=r"ReactJoin\:(.*)", onlysubs=False)
async def joinreact(event):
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
    game["state"] = "wait"
    save_games(event, games)
    names = (mention(game["player1"]), mention(game["player2"]))
    buttons = [[Button.inline("🔴", f"ReactPress:{game_id}")]]
    await event.edit(text=client.getstrings(STRINGS)["wait"].format(*names), buttons=buttons)
    asyncio.create_task(_turn_green(event, game_id, names))


async def _turn_green(event, game_id, names):
    await asyncio.sleep(random.uniform(2, 6))
    games = load_games(event)
    game = games.get(game_id)
    if not game or game["state"] != "wait":
        return
    game["state"] = "go"
    game["gotime"] = time.time()
    save_games(event, games)
    buttons = [[Button.inline("🟢 PRESS!", f"ReactPress:{game_id}")]]
    try:
        await event.edit(text=client.getstrings(STRINGS)["go"].format(*names), buttons=buttons)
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
    if pid not in (str(game["player1"]), str(game["player2"])):
        return await event.answer(client.getstrings(STRINGS)["notplayer"], alert=True)
    other = game["player2"] if pid == str(game["player1"]) else game["player1"]
    state = game["state"]
    games.pop(game_id, None)
    save_games(event, games)
    if state == "wait":
        text = client.getstrings(STRINGS)["toosoon"].format(mention(event.sender_id), mention(other))
    else:
        ms = int((time.time() - game["gotime"]) * 1000)
        text = client.getstrings(STRINGS)["win"].format(mention(event.sender_id), ms)
    await event.edit(text=text)
