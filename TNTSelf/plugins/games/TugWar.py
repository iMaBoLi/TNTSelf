from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention
import secrets
import time

__NAME__ = "Tug Of War"
__INFO__ = {
    "Help": "To Create Tug Of War Game And Play With Friends!",
    "Commands": {
        "{CMD}GMTug": {
            "Help": "To Play Tug Of War",
            "Note": "Both players tap Pull as fast as they can. Drag the rope 5 steps to your side to win."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**🎮 The New Tug Of War Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "board": "**🪢 Tug Of War**\n\n{} ✖ {}\n\n{}\n\n**{STR} Tap Pull Faster Than Your Rival!**",
    "win": "**🪢 Tug Of War Is Ended!**\n\n{} ✖ {}\n\n{}\n\n**🎉 Winner:** {}",
}

STORE = Store("TUG_GAMES", max_age=3600)
LIMIT = 5


def rope(pos):
    cells = ["▫️"] * (2 * LIMIT + 1)
    cells[pos + LIMIT] = "🚩"
    return "1️⃣ " + "".join(cells) + " 2️⃣"


def keyboard(game_id):
    return [[Button.inline("💪 Pull!", f"TugPull:{game_id}")]]


@client.Command(command="GMTug")
async def tuggame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "TugGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="TugGAME")
async def inlinetug(event):
    game_id = secrets.token_hex(nbytes=5)
    games = STORE.load()
    games[game_id] = {"player1": event.sender_id, "player2": None, "pos": 0, "created": time.time()}
    STORE.save(games)
    buttons = [[Button.inline("• Join Game •", f"TugJoin:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Tug Of War 🪢",
                                              text=client.getstrings(STRINGS)["creategame"], buttons=buttons)])


@client.Callback(data=r"TugJoin\:(.*)", onlysubs=False)
async def jointug(event):
    game_id = event.data_match.group(1).decode("utf-8")
    games = STORE.load()
    game = games.get(game_id)
    if not game:
        return await event.edit(client.getstrings(STRINGS)["notgame"])
    if game["player2"] is not None:
        return await event.answer(client.getstrings(STRINGS)["notplayer"], alert=True)
    if event.sender_id == game["player1"]:
        return await event.answer(client.getstrings(STRINGS)["playself"], alert=True)
    game["player2"] = event.sender_id
    STORE.save(games)
    text = client.getstrings(STRINGS)["board"].format(mention(game["player1"]), mention(game["player2"]), rope(0))
    await event.edit(text=text, buttons=keyboard(game_id))


@client.Callback(data=r"TugPull\:(.*)", onlysubs=False)
async def pulltug(event):
    game_id = event.data_match.group(1).decode("utf-8")
    games = STORE.load()
    game = games.get(game_id)
    strings = client.getstrings(STRINGS)
    if not game:
        return await event.edit(strings["notgame"])
    if event.sender_id not in (game["player1"], game["player2"]):
        return await event.answer(strings["notplayer"], alert=True)
    game["pos"] += -1 if event.sender_id == game["player1"] else 1
    p1, p2 = mention(game["player1"]), mention(game["player2"])
    if abs(game["pos"]) >= LIMIT:
        games.pop(game_id, None)
        STORE.save(games)
        return await event.edit(text=strings["win"].format(p1, p2, rope(game["pos"]), mention(event.sender_id)))
    STORE.save(games)
    await event.edit(text=strings["board"].format(p1, p2, rope(game["pos"])), buttons=keyboard(game_id))
