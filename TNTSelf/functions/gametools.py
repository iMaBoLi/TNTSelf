"""Small helpers shared by the inline multiplayer games."""
import time

from TNTSelf import client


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
