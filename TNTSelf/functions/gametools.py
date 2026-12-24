"""Small helpers shared by the inline multiplayer games."""
import time

from TNTSelf.compat import Button

from TNTSelf import client
from TNTSelf.functions import economy


def mention(user_id):
    return f"[{user_id}](tg://user?id={user_id})"


class Store:
    """Persist games in the database under one key and drop stale ones."""

    def __init__(self, key, max_age=6 * 3600):
        self.key = key
        self.max_age = max_age

    def load(self):
        games = client.DB.get_key(self.key) or {}
        limit = time.time() - self.max_age
        return {gid: g for gid, g in games.items() if g.get("created", time.time()) >= limit}

    def save(self, games):
        client.DB.set_key(self.key, games)


FIRST_MOVE = ("first", "First Move", ["Random", "Host", "Guest"])


def first_player(game):
    """Pick who moves first from the lobby `first` setting."""
    import random
    choice = game.get("settings", {}).get("first", "Random")
    if choice == "Host":
        return game["player1"]
    if choice == "Guest":
        return game["player2"]
    return random.choice([game["player1"], game["player2"]])


class Lobby:
    """Pre-game lobby: the host tunes the settings, a guest joins, the host starts.

    spec:   list of (key, label, values) - the first value is the default.
    load:   callable returning the games dict; save: callable taking the dict.
    start:  async callable(event, games, game_id, game) that begins the game.
    """

    def __init__(self, prefix, title, emoji, spec, load, save, start, note=""):
        self.prefix, self.title, self.emoji = prefix, title, emoji
        self.spec, self.load, self.save, self.start, self.note = spec, load, save, start, note
        # Every lobby game can be played for coins; the loser pays the winner at the end.
        self.spec = list(spec) + [("bet", "Bet Coins", [0, 10, 25, 50, 100, 250, 500])]
        client.Callback(data=prefix + r"Join\:(.*)", onlysubs=False)(self._join)
        client.Callback(data=prefix + r"Opt\:(.*)\:(\d+)", onlysubs=False)(self._option)
        client.Callback(data=prefix + r"Go\:(.*)", onlysubs=False)(self._go)
        client.Callback(data=prefix + r"Cancel\:(.*)", onlysubs=False)(self._cancel)

    def defaults(self):
        return {key: values[0] for key, _, values in self.spec}

    def text(self, game):
        guest = mention(game["player2"]) if game["player2"] else "⏳ Waiting..."
        lines = [f"**֍ New {self.title} Game {self.emoji}**", "",
                 f"**֍ Host:** {mention(game['player1'])}", f"**֍ Guest:** {guest}", ""]
        if self.spec:
            lines.append("**֍ Settings** (Only The Host Can Change Them):")
            for key, label, _ in self.spec:
                lines.append(f"▪️ {label}: `{game['settings'].get(key, 0)}`")
            lines.append("")
        if self.note:
            lines += [self.note, ""]
        lines.append("▶️ The Host Presses Start When A Guest Has Joined." if not game["player2"]
                     else "▶️ Waiting For The Host To Press Start.")
        return "\n".join(lines)

    def buttons(self, game_id, game):
        opts = [Button.inline(f"{label}: {game['settings'].get(key, 0)}", f"{self.prefix}Opt:{game_id}:{i}")
                for i, (key, label, _) in enumerate(self.spec)]
        rows = [opts[i:i + 2] for i in range(0, len(opts), 2)]
        if game["player2"]:
            rows.append([Button.inline("▶️ Start", f"{self.prefix}Go:{game_id}")])
        else:
            rows.append([Button.inline("• Join Game •", f"{self.prefix}Join:{game_id}")])
        rows.append([Button.inline("❌ Cancel", f"{self.prefix}Cancel:{game_id}")])
        return rows

    def new(self, event, extra=None):
        """Build a fresh lobby game dict for the inline handler."""
        game = {"player1": event.sender_id, "player2": None, "settings": self.defaults(),
                "started": False, "created": time.time()}
        game.update(extra or {})
        return game

    def article(self, event, game_id, game, name):
        return event.builder.article(name, text=self.text(game), buttons=self.buttons(game_id, game))

    async def _refresh(self, event, game_id, game):
        await event.edit(text=self.text(game), buttons=self.buttons(game_id, game))

    def _get(self, event):
        games = self.load()
        game_id = event.data_match.group(1).decode("utf-8")
        return games, game_id, games.get(game_id)

    async def _join(self, event):
        games, game_id, game = self._get(event)
        if not game:
            return await event.edit("**֍ The Game Is Already Ended Or Not Found!**")
        if game["player2"] is not None or game.get("started"):
            return await event.answer("🚫 The Game Is Full!", alert=True)
        if event.sender_id == game["player1"]:
            return await event.answer("🚫 You Cannot Play Against With Yourself!", alert=True)
        if not economy.can_bet(event.sender_id, game):
            return await event.answer("🚫 Your Coins Are Not Enough For This Bet!", alert=True)
        game["player2"] = event.sender_id
        self.save(games)
        await self._refresh(event, game_id, game)

    async def _option(self, event):
        games, game_id, game = self._get(event)
        if not game:
            return await event.edit("**֍ The Game Is Already Ended Or Not Found!**")
        if event.sender_id != game["player1"]:
            return await event.answer("🚫 Only The Host Can Change Settings!", alert=True)
        if game.get("started"):
            return await event.answer("🚫 The Game Is Already Started!", alert=True)
        key, _, values = self.spec[int(event.data_match.group(2))]
        current = game["settings"].get(key, values[0])
        game["settings"][key] = values[(values.index(current) + 1) % len(values)] if current in values else values[0]
        self.save(games)
        await self._refresh(event, game_id, game)

    async def _go(self, event):
        games, game_id, game = self._get(event)
        if not game:
            return await event.edit("**֍ The Game Is Already Ended Or Not Found!**")
        if event.sender_id != game["player1"]:
            return await event.answer("🚫 Only The Host Can Start The Game!", alert=True)
        if not game["player2"] or game.get("started"):
            return await event.answer("⏳ Wait For A Guest To Join!", alert=True)
        if not (economy.can_bet(game["player1"], game) and economy.can_bet(game["player2"], game)):
            return await event.answer("🚫 A Player Does Not Have Enough Coins For This Bet!", alert=True)
        game["started"] = True
        await self.start(event, games, game_id, game)

    async def _cancel(self, event):
        games, game_id, game = self._get(event)
        if not game:
            return await event.edit("**֍ The Game Is Already Ended Or Not Found!**")
        if event.sender_id != game["player1"]:
            return await event.answer("🚫 Only The Host Can Cancel The Game!", alert=True)
        games.pop(game_id, None)
        self.save(games)
        await event.edit("**֍ The Game Was Cancelled By The Host.**")
