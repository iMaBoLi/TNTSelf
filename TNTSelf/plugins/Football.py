from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import requests
from telethon import Button

from TNTSelf import client

__NAME__ = "Football"
BASE = "https://www.fotmob.com/api/data"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; TNTSelf/1.0)", "Accept": "application/json"}
LEAGUES = {
    "UCL": (42, "Champions League", "لیگ قهرمانان اروپا"),
    "UEL": (73, "Europa League", "لیگ اروپا"),
    "PL": (47, "Premier League", "لیگ برتر انگلیس"),
    "LL": (87, "La Liga", "لالیگا"),
    "SA": (55, "Serie A", "سری آ ایتالیا"),
    "BL": (54, "Bundesliga", "بوندسلیگا"),
    "L1": (53, "Ligue 1", "لوشامپیونه"),
    "LP": (61, "Liga Portugal", "لیگ پرتغال"),
    "SPL": (536, "Saudi Pro League", "لیگ حرفه‌ای عربستان"),
    "IPL": (523, "Iran Pro League", "لیگ برتر ایران"),
    "ACL": (525, "AFC Champions League", "لیگ قهرمانان آسیا"),
    "FWC": (77, "World Cup", "جام جهانی"),
}
PARTS = {
    "table": ("📊 Standings", "📊 جدول رده‌بندی"),
    "matches": ("⚽ Fixtures & results", "⚽ بازی‌ها و نتایج"),
    "topgoals": ("🥅 Top scorers", "🥅 گلزنان برتر"),
    "topassist": ("🎯 Top assists", "🎯 پاسورهای برتر"),
    "topplayers": ("⭐ Top rated players", "⭐ بازیکنان برتر"),
    "transfers": ("🔁 Transfers", "🔁 نقل‌وانتقالات"),
}
__INFO__ = {
    "Help": "Live football hub: leagues, standings, fixtures, results and player leaders.",
    "Help_fa": "مرکز فوتبال: لیگ‌ها، جدول، مسابقات، نتایج و آمار بازیکنان.",
    "Commands": {"{CMD}SFoot": {"Help": "Open the interactive football center.", "Help_fa": "باز کردن مرکز تعاملی فوتبال."}},
}
client.HELP.update({__NAME__: __INFO__})

def _fa(event):
    try:
        from TNTSelf.functions.i18n import get_language
        account = getattr(event.client, "user", None) or event.client
        db = getattr(account, "DB", None) or getattr(event.client, "DB", None)
        return get_language("self", account_db=db, global_db=client.DB) == "fa"
    except Exception:
        return False

def _get_json(path, **params):
    response = requests.get(f"{BASE}/{path}", params=params, headers=HEADERS, timeout=(6, 18))
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict):
        raise ValueError("FotMob returned an unexpected response")
    return data

def get_league_data(league_id, part):
    data = _get_json("leagues", id=int(league_id), ccode3="IRN")
    if part == "table":
        tables = data.get("table") or []
        if tables and isinstance(tables[0], dict):
            return (tables[0].get("data") or {}).get("table", {}).get("all", [])
        return []
    if part == "matches":
        fixtures = data.get("fixtures") or data.get("matches") or {}
        if isinstance(fixtures, dict):
            return fixtures.get("allMatches") or fixtures.get("matches") or fixtures.get("all") or []
        return fixtures if isinstance(fixtures, list) else []
    if part == "transfers":
        transfers = data.get("transfers") or {}
        return transfers.get("data", []) if isinstance(transfers, dict) else transfers
    if part in ("topgoals", "topassist", "topplayers"):
        return _leaders(data, part)
    return data

def _leaders(data, part):
    overview = data.get("overview") or {}
    top = overview.get("topPlayers") or {}
    key = {"topgoals": "byGoals", "topassist": "byAssists", "topplayers": "byRating"}[part]
    section = top.get(key) or {}
    players = section.get("players") or section.get("topThree") or []
    if players:
        return players
    stats = (data.get("stats") or {}).get("players") or []
    terms = {"topgoals": "goal", "topassist": "assist", "topplayers": "rating"}
    for stat in stats:
        if terms[part] in str(stat.get("header", "")).lower():
            return stat.get("players") or stat.get("topThree") or stat.get("ranking") or []
    return []

def get_today_matches(date=None):
    date = date or datetime.now(timezone.utc).strftime("%Y%m%d")
    data = _get_json("matches", date=date, timezone="UTC", ccode3="IRN")
    result = []
    for league in data.get("leagues") or []:
        for match in league.get("matches", []) or []:
            if isinstance(match, dict):
                match["_league_name"] = league.get("name", "Football")
                result.append(match)
    return result

def _owner(event):
    return int(getattr(event, "sender_id", 0) or getattr(getattr(event, "query", None), "user_id", 0) or 0)

def _button(owner, label, action):
    return Button.inline(label, data=f"FT:{owner}:{action}")

def _home_text(fa):
    return ("⚽ **مرکز فوتبال TNT SELF**\n\n📡 اطلاعات مسابقات، جدول لیگ‌ها و آمار بازیکنان\n✨ یک لیگ یا بازی‌های امروز را انتخاب کن."
            if fa else "⚽ **TNT SELF · FOOTBALL CENTER**\n\n📡 Fixtures, standings and player statistics\n✨ Choose a league or today's matches.")

def _home_buttons(owner, fa):
    buttons = []
    for code, (_, en, fa_name) in LEAGUES.items():
        buttons.append(_button(owner, "🏆 " + (fa_name if fa else en), f"L:{code}"))
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    rows.insert(0, [_button(owner, "📅 بازی‌های امروز" if fa else "📅 Today's matches", "TODAY:1")])
    rows.append([_button(owner, "✖️ بستن" if fa else "✖️ Close", "CLOSE")])
    return rows

def _league_buttons(owner, fa, code):
    buttons = [_button(owner, labels[1 if fa else 0], f"P:{code}:{key}:1") for key, labels in PARTS.items()]
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    rows.append([_button(owner, "↩️ لیگ‌ها" if fa else "↩️ Leagues", "BACK"),
                 _button(owner, "✖️ بستن" if fa else "✖️ Close", "CLOSE")])
    return rows

def _pages(items, page, size=10):
    total = max(1, (len(items) + size - 1) // size)
    page = max(1, min(page, total))
    return items[(page - 1) * size:page * size], page, total

def _value(obj, *keys, default="—"):
    if not isinstance(obj, dict):
        return default
    for key in keys:
        value = obj.get(key)
        if value not in (None, ""):
            return value
    return default

def _render_part(code, part, items, page, fa):
    league_name = LEAGUES[code][2 if fa else 1]
    labels = PARTS[part]
    chunk, page, total = _pages(items, page)
    title = f"🏆 **{league_name}**\n{labels[1 if fa else 0]} · {page}/{total}\n\n"
    lines = []
    for index, item in enumerate(chunk, (page - 1) * 10 + 1):
        if part == "table":
            lines.append(f"{index}. **{_value(item, 'name')}** — {_value(item, 'pts', 'points')} pts | {_value(item, 'played')} P | {_value(item, 'goalConDiff', 'goalDifference')} GD")
        elif part == "matches":
            home = _value(item.get("home", {}), "name", "shortName")
            away = _value(item.get("away", {}), "name", "shortName")
            status = item.get("status") or {}
            score = _value(status, "scoreStr", default="")
            time = _value(status, "reason", "utcTime", default=_value(item, "time", default=""))
            lines.append(f"{index}. **{home}** {score or 'VS'} **{away}**\n   ⏱ {time}")
        else:
            name = _value(item, "name", "playerName", "participant")
            team = _value(item, "teamName", "team", "team_name", default="")
            stat = _value(item, "goals", "assists", "rating", "value", "statValue")
            lines.append(f"{index}. **{name}**" + (f" · {team}" if team != "—" else "") + f" — {stat}")
    return title + ("\n\n".join(lines) if lines else ("اطلاعاتی در دسترس نیست." if fa else "No data available.")), page, total

def _render_today(items, page, fa):
    chunk, page, total = _pages(items, page)
    title = ("📅 **بازی‌های امروز**" if fa else "📅 **Today's matches**") + f" · {page}/{total}\n\n"
    lines = []
    for i, match in enumerate(chunk, (page - 1) * 10 + 1):
        home = _value(match.get("home", {}), "name", "shortName")
        away = _value(match.get("away", {}), "name", "shortName")
        status = match.get("status") or {}
        score = _value(status, "scoreStr", default="VS")
        time = _value(status, "reason", "utcTime", default=_value(match, "time", default=""))
        league = _value(match, "_league_name", default="")
        lines.append(f"{i}. **{home}** {score} **{away}**\n   🏆 {league} · ⏱ {time}")
    return title + ("\n\n".join(lines) if lines else ("امروز مسابقه‌ای پیدا نشد." if fa else "No matches found today.")), page, total

@client.Command(command="SFoot")
async def getfootballpanel(event):
    await event.edit(client.STRINGS["wait"])
    try:
        results = await event.client.inline_query(client.bot.me.username, "Football")
        if not results:
            return await event.edit("مرکز فوتبال در دسترس نیست." if _fa(event) else "Football center is unavailable.")
        await results[0].click(event.chat_id)
        await event.delete()
    except Exception as exc:
        await event.edit(("خطا در باز کردن فوتبال: " if _fa(event) else "Could not open football: ") + str(exc)[:160])

@client.Inline(pattern="Football")
async def football_inline(event):
    fa = _fa(event)
    owner = _owner(event)
    await event.answer([event.builder.article("TNT SELF · Football", text=_home_text(fa), buttons=_home_buttons(owner, fa))])

@client.Callback(data=r"^FT:(\d+):L:([A-Z0-9]+)$")
async def football_league(event):
    owner = int(event.data_match.group(1))
    code = event.data_match.group(2).decode()
    if code not in LEAGUES:
        return await event.answer("League not found.", alert=True)
    fa = _fa(event)
    name = LEAGUES[code][2 if fa else 1]
    text = ("🏆 **" + name + "**\n\nبخش موردنظر را انتخاب کن." if fa else "🏆 **" + name + "**\n\nChoose a section.")
    await event.edit(text, buttons=_league_buttons(owner, fa, code))

@client.Callback(data=r"^FT:(\d+):P:([A-Z0-9]+):([a-z]+):(\d+)$")
async def football_part(event):
    owner = int(event.data_match.group(1))
    code = event.data_match.group(2).decode()
    part = event.data_match.group(3).decode()
    page = int(event.data_match.group(4))
    if code not in LEAGUES or part not in PARTS:
        return await event.answer("Invalid selection.", alert=True)
    fa = _fa(event)
    await event.edit("⏳ در حال دریافت اطلاعات..." if fa else "⏳ Loading football data...")
    try:
        items = await asyncio.to_thread(get_league_data, LEAGUES[code][0], part)
        text, page, total = _render_part(code, part, items or [], page, fa)
        nav = []
        if page > 1:
            nav.append(_button(owner, "◀️", f"P:{code}:{part}:{page-1}"))
        nav.append(_button(owner, f"{page}/{total}", "NOOP"))
        if page < total:
            nav.append(_button(owner, "▶️", f"P:{code}:{part}:{page+1}"))
        buttons = [nav, [_button(owner, "↩️ بازگشت" if fa else "↩️ Back", f"L:{code}"),
                         _button(owner, "✖️ بستن" if fa else "✖️ Close", "CLOSE")]]
        await event.edit(text[:3900], buttons=buttons)
    except Exception as exc:
        client.LOGS.exception("Football league request failed")
        await event.edit(("❌ دریافت اطلاعات لیگ ناموفق بود: " if fa else "❌ Could not load league data: ") + str(exc)[:350],
                         buttons=[[_button(owner, "↩️ بازگشت" if fa else "↩️ Back", f"L:{code}")]])

@client.Callback(data=r"^FT:(\d+):TODAY:(\d+)$")
async def football_today(event):
    owner = int(event.data_match.group(1))
    page = int(event.data_match.group(2))
    fa = _fa(event)
    await event.edit("⏳ در حال دریافت مسابقات..." if fa else "⏳ Loading today's matches...")
    try:
        items = await asyncio.to_thread(get_today_matches)
        text, page, total = _render_today(items, page, fa)
        nav = []
        if page > 1:
            nav.append(_button(owner, "◀️", f"TODAY:{page-1}"))
        nav.append(_button(owner, f"{page}/{total}", "NOOP"))
        if page < total:
            nav.append(_button(owner, "▶️", f"TODAY:{page+1}"))
        await event.edit(text[:3900], buttons=[nav, [_button(owner, "↩️ لیگ‌ها" if fa else "↩️ Leagues", "BACK"),
                                                        _button(owner, "✖️ بستن" if fa else "✖️ Close", "CLOSE")]])
    except Exception as exc:
        client.LOGS.exception("Football daily matches failed")
        await event.edit(("❌ دریافت مسابقات ناموفق بود: " if fa else "❌ Could not load matches: ") + str(exc)[:300],
                         buttons=[[_button(owner, "↩️ لیگ‌ها" if fa else "↩️ Leagues", "BACK")]])

@client.Callback(data=r"^FT:(\d+):BACK$")
async def football_back(event):
    owner = int(event.data_match.group(1))
    await event.edit(_home_text(_fa(event)), buttons=_home_buttons(owner, _fa(event)))

@client.Callback(data=r"^FT:(\d+):NOOP$")
async def football_noop(event):
    await event.answer()

@client.Callback(data=r"^FT:(\d+):CLOSE$")
async def football_close(event):
    await event.edit("✦ مرکز فوتبال بسته شد." if _fa(event) else "✦ Football center closed.")
