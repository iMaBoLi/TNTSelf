"""One coin ledger for every game, shared by all players and kept in the manager database."""
import random
import re
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from TNTSelf import client

KEY = "ECONOMY"
ZONE = ZoneInfo("Asia/Tehran")
START, WIN, DRAW, PLAY = 100, 20, 8, 3
PAIR_LIMIT = 10  # rewarded results per day against the same players, against farming
LOG_SIZE = 15
STREAK_BONUS, STREAK_CAP = 2, 10
DAILY_BASE, DAILY_STEP, DAILY_CAP = 50, 10, 10
NAMES = {}  # user_id -> first name, learned from button presses

# name: price
BADGES = {
    "🥉 Rookie": 100,
    "🎯 Sharpshooter": 300,
    "🔥 Unstoppable": 600,
    "🧠 Mastermind": 1000,
    "🐺 Wolf": 1500,
    "🦁 King": 2500,
    "💎 Diamond": 5000,
    "👑 Legend": 10000,
}


def today():
    return datetime.now(ZONE).date().isoformat()


def clean(name):
    return re.sub(r"[\[\]()`*_~|\n]+", " ", str(name or "")).strip()[:20]


def remember(user):
    """Keep the display name of a player for the leaderboard."""
    if user and getattr(user, "first_name", None):
        name = clean(user.first_name)
        if name:
            NAMES[user.id] = name


def book():
    return client.DB.get_key(KEY) or {}


def save(data):
    client.DB.set_key(KEY, data)


def row_of(data, uid):
    uid = int(uid)
    row = data.get(str(uid))
    if row is None:
        row = data[str(uid)] = {"coins": START, "wins": 0, "losses": 0, "draws": 0, "streak": 0, "best": 0}
    if NAMES.get(uid):
        row["name"] = NAMES[uid]
    return row


def wallet(uid):
    data = book()
    row = row_of(data, uid)
    save(data)
    return row


def name_of(uid, row=None):
    return (row or {}).get("name") or NAMES.get(int(uid)) or str(uid)


def mention(uid, row=None):
    return f"[{name_of(uid, row)}](tg://user?id={uid})"


def log(row, amount, reason):
    row["log"] = (row.get("log") or [])[-(LOG_SIZE - 1):] + [[int(time.time()), amount, reason]]


def change(uid, amount, reason):
    """Add (or take) coins. Returns False when the balance is too low."""
    data = book()
    row = row_of(data, uid)
    if row["coins"] + amount < 0:
        save(data)
        return False
    row["coins"] += amount
    log(row, amount, reason)
    save(data)
    return True


def level(row):
    return int((row.get("wins", 0) * 3 + row.get("losses", 0) + row.get("draws", 0)) ** 0.5) + 1


def _allowed(row, rivals):
    """Count one rewarded result against these rivals; False once the daily limit is used."""
    day = row.get("day")
    if not day or day.get("date") != today():
        day = row["day"] = {"date": today(), "count": {}}
    key = ",".join(sorted(map(str, rivals))) or "solo"
    day["count"][key] = day["count"].get(key, 0) + 1
    return day["count"][key] <= PAIR_LIMIT


def result(game, winners=(), losers=(), draws=(), bet=0):
    """Record the end of a game and return the coin lines to show under the final board."""
    winners, losers, draws = [[int(u) for u in group] for group in (winners, losers, draws)]
    players = winners + losers + draws
    data = book()
    pot = 0
    if bet and winners and losers:
        for uid in losers:
            row = row_of(data, uid)
            paid = min(bet, row["coins"])
            row["coins"] -= paid
            log(row, -paid, f"Bet Lost: {game}")
            pot += paid
    share = pot // len(winners) if winners else 0
    lines = []
    for uid in players:
        row = row_of(data, uid)
        rewarded = _allowed(row, [u for u in players if u != uid])
        gain = 0
        if uid in winners:
            row["wins"] += 1
            row["streak"] = row.get("streak", 0) + 1
            row["best"] = max(row.get("best", 0), row["streak"])
            games = row.setdefault("games", {})
            games[game] = games.get(game, 0) + 1
            if rewarded:
                gain = WIN + STREAK_BONUS * min(row["streak"] - 1, STREAK_CAP)
        elif uid in losers:
            row["losses"] += 1
            row["streak"] = 0
            gain = PLAY if rewarded else 0
        else:
            row["draws"] += 1
            gain = DRAW if rewarded else 0
        extra = share if uid in winners else 0
        row["coins"] += gain + extra
        if gain + extra:
            log(row, gain + extra, game)
        shown = gain + extra - (min(bet, pot) if bet and uid in losers else 0)
        fire = f" 🔥{row['streak']}" if uid in winners and row["streak"] > 1 else ""
        lines.append(f"▪️ {mention(uid, row)} : `{shown:+}` 🪙 `{row['coins']}`{fire}")
    save(data)
    return "\n\n**֍ Coins:**\n" + "\n".join(lines)


def duel(game, winner, title):
    """A two player game with a winner; ``game`` is the lobby game dict."""
    first, second = int(game["player1"]), int(game["player2"])
    winner = int(winner)
    loser = second if winner == first else first
    return result(title, [winner], [loser], bet=int((game.get("settings") or {}).get("bet", 0)))


def draw(game, title):
    return result(title, draws=[game["player1"], game["player2"]])


def can_bet(uid, game):
    return wallet(uid)["coins"] >= int((game.get("settings") or {}).get("bet", 0))


def daily(uid):
    """Claim the daily reward. Returns (amount, streak); amount is 0 if already claimed."""
    data = book()
    row = row_of(data, uid)
    last, streak = row.get("daily"), row.get("daily_streak", 0)
    if last == today():
        save(data)
        return 0, streak
    yesterday = (datetime.now(ZONE) - timedelta(days=1)).date().isoformat()
    streak = streak + 1 if last == yesterday else 1
    amount = DAILY_BASE + DAILY_STEP * min(streak - 1, DAILY_CAP)
    if random.random() < 0.05:
        amount *= 3
    row.update(daily=today(), daily_streak=streak)
    row["coins"] += amount
    log(row, amount, "Daily Reward")
    save(data)
    return amount, streak


def ranking(order="coins", only=None):
    """[(uid, row)] sorted by ``coins``, ``wins`` or ``best``; ``only`` limits the players."""
    rows = [(int(uid), row) for uid, row in book().items() if only is None or int(uid) in only]
    return sorted(rows, key=lambda item: (-item[1].get(order, 0), -item[1].get("coins", 0)))


def top_text(order="coins", only=None, count=10, title="Top Players"):
    rows = ranking(order, only)[:count]
    if not rows:
        return "**֍ No Player Has Been Recorded Yet.**"
    medals = ["🥇", "🥈", "🥉"]
    lines = [f"**֍ {title}**", ""]
    for index, (uid, row) in enumerate(rows):
        badge = f" {row['badge'].split()[0]}" if row.get("badge") else ""
        lines.append(f"{medals[index] if index < 3 else f'`{index + 1}.`'} {mention(uid, row)}{badge} : "
                     f"`{row.get(order, 0)}`" + (" 🪙" if order == "coins" else ""))
    return "\n".join(lines)
