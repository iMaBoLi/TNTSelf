from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention, Lobby, FIRST_MOVE, first_player
import random
import secrets

__NAME__ = "Bomb Pass"
__INFO__ = {
    "Help": "To Create Bomb Pass Game And Play With Friends!",
    "Commands": {
        "{CMD}GMBomb": {
            "Help": "To Play Bomb Pass",
            "Note": "Before Starting The Host Sets The Maximum Fuse Length And Who Starts Holding The Bomb. The Fuse Is A Secret Random Number. Pass The Bomb Back And Forth; Whoever Is Holding It When It Explodes Loses."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**֍ The New Bomb Pass Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notholder": "⏳ You Are Not Holding The Bomb!",
    "board": "**֍ Bomb Pass**\n\n{} ✖ {}\n\n**֍ {}** Is Holding The Bomb!\n\n**{STR} Passes:** `{}`\n**֍ Pass It Before It Explodes!**",
    "boom": "**֍ BOOM!**\n\n{} ✖ {}\n\n**{}** Was Holding The Bomb When It Exploded!\n\n**֍ Winner:** {}",
}

STORE = Store("BOMB_GAMES", 3600)


def keyboard(game_id):
    return [[Button.inline("🔥 Pass The Bomb", f"BombPress:{game_id}")]]


def render(game):
    return client.getstrings(STRINGS)["board"].format(
        mention(game["player1"]), mention(game["player2"]),
        mention(game["holder"]), game["passes"])


@client.Command(command="GMBomb")
async def bombgame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "BombGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="BombGAME")
async def inlinebomb(event):
    game_id = secrets.token_hex(nbytes=5)
    games = STORE.load()
    games[game_id] = LOBBY.new(event, {"holder": None, "fuse": 0, "passes": 0})
    STORE.save(games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - Bomb Pass 💣")])


async def startbomb(event, games, game_id, game):
    limit = int(game["settings"]["fuse"])
    game["fuse"] = random.randint(max(2, limit // 2), limit)
    game["holder"] = first_player(game)
    game["passes"] = 0
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id))


LOBBY = Lobby("Bomb", "Bomb Pass", "💣", [
    ("fuse", "Max Fuse Length", [8, 5, 6, 10, 12, 15]),
    FIRST_MOVE,
], STORE.load, STORE.save, startbomb)


@client.Callback(data=r"BombPress\:(.*)", onlysubs=False)
async def pressbomb(event):
    game_id = event.data_match.group(1).decode("utf-8")
    games = STORE.load()
    game = games.get(game_id)
    strings = client.getstrings(STRINGS)
    if not game:
        return await event.edit(strings["notgame"])
    if event.sender_id not in (game["player1"], game["player2"]):
        return await event.answer(strings["notplayer"], alert=True)
    if event.sender_id != game["holder"]:
        return await event.answer(strings["notholder"], alert=True)
    game["fuse"] -= 1
    game["passes"] += 1
    if game["fuse"] <= 0:
        games.pop(game_id, None)
        STORE.save(games)
        other = game["player2"] if event.sender_id == game["player1"] else game["player1"]
        text = strings["boom"].format(mention(game["player1"]), mention(game["player2"]),
                                      mention(event.sender_id), mention(other))
        return await event.edit(text=text + economy.duel(game, other, "Bomb Pass"))
    game["holder"] = game["player2"] if event.sender_id == game["player1"] else game["player1"]
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id))
