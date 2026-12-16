from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention
import secrets
import time

__NAME__ = "Nim"
__INFO__ = {
    "Help": "To Create Nim Sticks Game And Play With Friends!",
    "Commands": {
        "{CMD}GMNim": {
            "Help": "To Play Nim Sticks",
            "Note": "21 sticks, each turn you take 1 to 3. Whoever takes the last stick wins."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**🎮 The New Nim Game Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notturn": "⏳ Wait For Your Turn!",
    "board": "**🪵 Nim Sticks**\n\n{} ✖ {}\n\n{}\n\n**Sticks Left:** `{}`\n**{STR} Turn:** {}",
    "win": "**🪵 Nim Sticks Is Ended!**\n\n{} ✖ {}\n\n**🎉 Winner:** {}\n**Moves:** `{}`",
}

STORE = Store("NIM_GAMES")
START = 21


def sticks(count):
    return ("🪵" * count) or "—"


def keyboard(game_id, left):
    row = [Button.inline(f"Take {n}", f"NimTake:{game_id}:{n}") for n in (1, 2, 3) if n <= left]
    return [row]


def render(game):
    return client.getstrings(STRINGS)["board"].format(
        mention(game["player1"]), mention(game["player2"]), sticks(game["left"]), game["left"],
        mention(game["turn"]))


@client.Command(command="GMNim")
async def nimgame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "NimGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="NimGAME")
async def inlinenim(event):
    game_id = secrets.token_hex(nbytes=5)
    games = STORE.load()
    games[game_id] = {"player1": event.sender_id, "player2": None, "left": START, "turn": event.sender_id,
                      "moves": 0, "created": time.time()}
    STORE.save(games)
    buttons = [[Button.inline("• Join Game •", f"NimJoin:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Nim Sticks 🪵",
                                              text=client.getstrings(STRINGS)["creategame"], buttons=buttons)])


@client.Callback(data=r"NimJoin\:(.*)", onlysubs=False)
async def joinnim(event):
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
    await event.edit(text=render(game), buttons=keyboard(game_id, game["left"]))


@client.Callback(data=r"NimTake\:(.*)\:(\d)", onlysubs=False)
async def takenim(event):
    game_id = event.data_match.group(1).decode("utf-8")
    amount = int(event.data_match.group(2))
    games = STORE.load()
    game = games.get(game_id)
    strings = client.getstrings(STRINGS)
    if not game:
        return await event.edit(strings["notgame"])
    if event.sender_id not in (game["player1"], game["player2"]):
        return await event.answer(strings["notplayer"], alert=True)
    if event.sender_id != game["turn"]:
        return await event.answer(strings["notturn"], alert=True)
    if not 1 <= amount <= min(3, game["left"]):
        return await event.answer("🚫", alert=True)
    game["left"] -= amount
    game["moves"] += 1
    if game["left"] == 0:
        games.pop(game_id, None)
        STORE.save(games)
        return await event.edit(text=strings["win"].format(
            mention(game["player1"]), mention(game["player2"]), mention(event.sender_id), game["moves"]))
    game["turn"] = game["player2"] if event.sender_id == game["player1"] else game["player1"]
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game["left"]))
