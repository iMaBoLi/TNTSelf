"""Football Center — powered by ESPN's public (keyless) soccer endpoints.

The previous FotMob backend now requires signed tokens (HTTP 401), which is why
almost every option failed. This rewrite uses ESPN with host fallback, caching,
timeouts and defensive parsing so one malformed field never breaks a screen.
"""
from __future__ import annotations

import asyncio
import time
from datetime import datetime, timedelta, timezone

import requests
from telethon import Button

from TNTSelf import client

__NAME__ = "Football"
HOSTS = ("https://site.web.api.espn.com/apis", "https://site.api.espn.com/apis")
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36",
           "Accept": "application/json"}
TEHRAN = timezone(timedelta(hours=3, minutes=30))
CACHE_TTL = 45
PAGE = 8

# code: (espn slug, English, Persian, flag)
LEAGUES = {
    "UCL": ("uefa.champions", "Champions League", "لیگ قهرمانان اروپا", "🏆"),
    "UEL": ("uefa.europa", "Europa League", "لیگ اروپا", "🏆"),
    "UECL": ("uefa.europa.conf", "Conference League", "لیگ کنفرانس", "🏆"),
    "PL": ("eng.1", "Premier League", "لیگ برتر انگلیس", "🏴󠁧󠁢󠁥󠁮󠁧󠁿"),
    "EFL": ("eng.2", "Championship", "چمپیونشیپ انگلیس", "🏴󠁧󠁢󠁥󠁮󠁧󠁿"),
    "FA": ("eng.fa", "FA Cup", "جام حذفی انگلیس", "🏴󠁧󠁢󠁥󠁮󠁧󠁿"),
    "LL": ("esp.1", "La Liga", "لالیگا", "🇪🇸"),
    "SA": ("ita.1", "Serie A", "سری آ ایتالیا", "🇮🇹"),
    "BL": ("ger.1", "Bundesliga", "بوندسلیگا", "🇩🇪"),
    "L1": ("fra.1", "Ligue 1", "لوشامپیونه", "🇫🇷"),
    "LP": ("por.1", "Liga Portugal", "لیگ پرتغال", "🇵🇹"),
    "ERE": ("ned.1", "Eredivisie", "اردیویزی", "🇳🇱"),
    "TUR": ("tur.1", "Süper Lig", "سوپرلیگ ترکیه", "🇹🇷"),
    "SPL": ("ksa.1", "Saudi Pro League", "لیگ عربستان", "🇸🇦"),
    "ACL": ("afc.champions", "AFC Champions League", "لیگ قهرمانان آسیا", "🌏"),
    "MLS": ("usa.1", "MLS", "ام‌ال‌اس", "🇺🇸"),
    "BRA": ("bra.1", "Brasileirão", "سری آ برزیل", "🇧🇷"),
    "ARG": ("arg.1", "Argentine Liga", "لیگ آرژانتین", "🇦🇷"),
    "LIB": ("conmebol.libertadores", "Copa Libertadores", "کوپا لیبرتادورس", "🌎"),
    "FWC": ("fifa.world", "World Cup", "جام جهانی", "🌍"),
    "EURO": ("uefa.euro", "UEFA Euro", "یورو", "🇪🇺"),
}
SECTIONS = {
    "table": ("📊 Standings", "📊 جدول رده‌بندی"),
    "live": ("🔴 Live now", "🔴 بازی‌های زنده"),
    "today": ("📅 Today", "📅 امروز"),
    "next": ("⏭ Next 7 days", "⏭ ۷ روز آینده"),
    "last": ("⏮ Last 7 days", "⏮ ۷ روز گذشته"),
    "goals": ("🥅 Top scorers", "🥅 گلزنان برتر"),
    "assists": ("🎯 Top assists", "🎯 پاسورهای برتر"),
    "teams": ("🛡 Teams", "🛡 تیم‌ها"),
    "news": ("📰 News", "📰 اخبار"),
}
__INFO__ = {
    "Help": "Football center: live scores, standings, fixtures, results, top scorers, match details and news for 20+ competitions.",
    "Help_fa": "مرکز فوتبال: نتایج زنده، جدول، برنامه و نتایج، گلزنان، جزئیات بازی و اخبار بیش از ۲۰ رقابت.",
    "Commands": {
        "{CMD}SFoot": {"Help": "Open the interactive football center.", "Help_fa": "باز کردن مرکز تعاملی فوتبال."},
        "{CMD}SFoot <Code>": {"Help": "Open a league directly (PL, LL, SA, BL, L1, UCL, ...).", "Help_fa": "باز کردن مستقیم یک لیگ (PL, LL, SA, BL, L1, UCL و ...).",
                              "Input": {"<Code>": {"en": "League code", "fa": "کد لیگ"}}},
        "{CMD}SLive": {"Help": "Show every live match right now (text).", "Help_fa": "نمایش تمام بازی‌های زنده (متنی)."},
    },
}
client.HELP.update({__NAME__: __INFO__})

_CACHE: dict = {}


def _fa(event):
    try:
        from TNTSelf.functions.i18n import get_language
        account = getattr(event.client, "user", None) or event.client
        db = getattr(account, "DB", None) or getattr(event.client, "DB", None)
        return get_language("self", account_db=db, global_db=client.DB) == "fa"
    except Exception:
        return False


def _get(path, **params):
    """Cached GET with host fallback. Runs in a worker thread."""
    key = (path, tuple(sorted(params.items())))
    hit = _CACHE.get(key)
    if hit and time.monotonic() - hit[0] < CACHE_TTL:
        return hit[1]
    last = None
    for host in HOSTS:
        try:
            r = requests.get(f"{host}/{path}", params=params, headers=HEADERS, timeout=(6, 20))
            r.raise_for_status()
            data = r.json()
            if isinstance(data, dict):
                if len(_CACHE) > 200:
                    _CACHE.clear()
                _CACHE[key] = (time.monotonic(), data)
                return data
        except Exception as exc:  # try next host
            last = exc
    raise RuntimeError(f"ESPN request failed: {last}")


def _slug(code):
    return LEAGUES[code][0]


# ---------------------------------------------------------------- data layer
def fetch_standings(code):
    data = _get(f"v2/sports/soccer/{_slug(code)}/standings")
    groups = []
    for child in data.get("children") or []:
        rows = []
        for entry in (child.get("standings") or {}).get("entries") or []:
            stats = {s.get("name"): s for s in entry.get("stats") or []}
            def val(name, default=0):
                s = stats.get(name)
                if not s:
                    return default
                v = s.get("value")
                return int(v) if isinstance(v, (int, float)) else default
            rows.append({
                "rank": val("rank", 0), "team": (entry.get("team") or {}).get("shortDisplayName") or (entry.get("team") or {}).get("displayName", "?"),
                "p": val("gamesPlayed"), "w": val("wins"), "d": val("ties"), "l": val("losses"),
                "gf": val("pointsFor"), "ga": val("pointsAgainst"), "gd": val("pointDifferential"), "pts": val("points"),
                "note": (entry.get("note") or {}).get("description", ""),
            })
        rows.sort(key=lambda r: (r["rank"] or 999))
        groups.append((child.get("name", ""), rows))
    return groups


def _match(event):
    comp = (event.get("competitions") or [{}])[0]
    teams = {c.get("homeAway"): c for c in comp.get("competitors") or []}
    home, away = teams.get("home") or {}, teams.get("away") or {}
    status = (comp.get("status") or event.get("status") or {})
    stype = status.get("type") or {}
    return {
        "id": str(event.get("id", "")),
        "home": (home.get("team") or {}).get("shortDisplayName") or (home.get("team") or {}).get("displayName", "?"),
        "away": (away.get("team") or {}).get("shortDisplayName") or (away.get("team") or {}).get("displayName", "?"),
        "hs": home.get("score"), "as": away.get("score"),
        "state": stype.get("state", "pre"), "detail": stype.get("shortDetail") or stype.get("detail") or "",
        "clock": status.get("displayClock", ""), "date": event.get("date", ""),
        "venue": ((comp.get("venue") or {}).get("fullName") or ""),
        "league": (event.get("_league") or ""), "slug": event.get("_slug", ""),
    }


def _scoreboard_day(code, day):
    data = _get(f"site/v2/sports/soccer/{_slug(code)}/scoreboard", dates=day.strftime("%Y%m%d"), limit=300)
    out = []
    for ev in data.get("events") or []:
        ev["_slug"] = _slug(code)
        out.append(_match(ev))
    return out


def fetch_scoreboard(code, start=None, end=None):
    """Matches for one day, or each day of start..end (ESPN rejects date ranges)."""
    from concurrent.futures import ThreadPoolExecutor
    start = start or datetime.now(timezone.utc)
    days = [start + timedelta(days=i) for i in range(((end or start) - start).days + 1)]
    if end and end < start:
        days = [end + timedelta(days=i) for i in range((start - end).days + 1)]
    with ThreadPoolExecutor(max_workers=7) as pool:
        results = list(pool.map(lambda d: _scoreboard_day(code, d), days))
    seen, out = set(), []
    for chunk in results:
        for m in chunk:
            if m["id"] not in seen:
                seen.add(m["id"])
                out.append(m)
    out.sort(key=lambda m: m["date"])
    return out


def fetch_live_global():
    now = datetime.now(timezone.utc)
    data = _get("site/v2/sports/soccer/all/scoreboard", dates=now.strftime("%Y%m%d"), limit=400)
    leagues = {str(l.get("id")): l.get("name", "") for l in data.get("leagues") or []}
    out = []
    for ev in data.get("events") or []:
        ev["_slug"] = "all"
        ev["_league"] = (ev.get("league") or {}).get("name") or ""
        m = _match(ev)
        if not m["league"]:
            comp = (ev.get("competitions") or [{}])[0]
            m["league"] = comp.get("altGameNote") or leagues.get(str(ev.get("leagueId", "")), "")
        out.append(m)
    return out


def fetch_leaders(code, kind):
    data = _get(f"site/v2/sports/soccer/{_slug(code)}/statistics")
    name = "goalsLeaders" if kind == "goals" else "assistsLeaders"
    for block in data.get("stats") or []:
        if block.get("name") == name:
            rows = []
            for item in block.get("leaders") or []:
                ath = item.get("athlete") or {}
                rows.append({"name": ath.get("displayName") or ath.get("shortName", "?"),
                             "team": ((ath.get("team") or item.get("team") or {}).get("displayName") or ""),
                             "value": int(item.get("value") or 0), "detail": item.get("displayValue", "")})
            return rows
    return []


def fetch_teams(code):
    data = _get(f"site/v2/sports/soccer/{_slug(code)}/teams")
    teams = []
    for sport in data.get("sports") or []:
        for league in sport.get("leagues") or []:
            for t in league.get("teams") or []:
                team = t.get("team") or {}
                teams.append(team.get("displayName", "?"))
    return sorted(teams)


def fetch_news(code):
    data = _get(f"site/v2/sports/soccer/{_slug(code)}/news", limit=12)
    return [{"title": a.get("headline", ""), "desc": a.get("description", ""),
             "url": ((a.get("links") or {}).get("web") or {}).get("href", "")} for a in data.get("articles") or []]


def fetch_summary(slug, event_id):
    data = _get(f"site/v2/sports/soccer/{slug}/summary", event=event_id)
    header = (data.get("header") or {})
    comp = (header.get("competitions") or [{}])[0]
    teams = {c.get("homeAway"): c for c in comp.get("competitors") or []}
    info = {"teams": teams, "status": (comp.get("status") or {}).get("type", {}),
            "details": comp.get("details") or [], "venue": ((data.get("gameInfo") or {}).get("venue") or {}).get("fullName", ""),
            "attendance": (data.get("gameInfo") or {}).get("attendance"),
            "stats": [], "events": []}
    for tm in (data.get("boxscore") or {}).get("teams") or []:
        info["stats"].append((tm.get("homeAway"), {s.get("name"): s.get("displayValue") for s in tm.get("statistics") or []}))
    for ke in data.get("keyEvents") or []:
        txt = (ke.get("type") or {}).get("text", "")
        if any(w in txt.lower() for w in ("goal", "card", "penalty")):
            info["events"].append(((ke.get("clock") or {}).get("displayValue", ""), txt, ke.get("shortText") or ke.get("text", "")))
    return info


# ----------------------------------------------------------------- rendering
def _local(iso):
    try:
        dt = datetime.strptime(iso, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc).astimezone(TEHRAN)
        return dt.strftime("%m/%d %H:%M")
    except Exception:
        return ""


def _line(m, fa):
    if m["state"] == "pre":
        mid, tail = "vs", "🕒 " + _local(m["date"]) + (" (تهران)" if fa else " (Tehran)")
    elif m["state"] == "in":
        mid, tail = f"{m['hs']} - {m['as']}", f"🔴 {m['clock'] or m['detail']}"
    else:
        mid, tail = f"{m['hs']} - {m['as']}", f"✅ {m['detail'] or 'FT'}"
    league = f" · {m['league']}" if m.get("league") else ""
    return f"**{m['home']}** {mid} **{m['away']}**\n   {tail}{league}"


def _page(items, page, size=PAGE):
    total = max(1, (len(items) + size - 1) // size)
    page = max(1, min(page, total))
    return items[(page - 1) * size:page * size], page, total


def _name(code, fa):
    return f"{LEAGUES[code][3]} {LEAGUES[code][2 if fa else 1]}"


def render_table(code, groups, fa):
    out = [f"📊 **{_name(code, fa)}**", ""]
    if not groups or not any(rows for _, rows in groups):
        return "\n".join(out + ["جدولی برای این رقابت وجود ندارد." if fa else "No table is available for this competition."])
    for gname, rows in groups[:6]:
        if len(groups) > 1:
            out.append(f"**{gname}**")
        out.append("`#  Team            P  W  D  L  GD  Pts`")
        for r in rows[:24] if len(groups) == 1 else rows[:6]:
            gd = f"{r['gd']:+d}"
            out.append(f"`{r['rank']:<2} {r['team'][:14]:<14} {r['p']:>2} {r['w']:>2} {r['d']:>2} {r['l']:>2} {gd:>3} {r['pts']:>3}`")
        out.append("")
    return "\n".join(out)[:3900]


def render_leaders(code, rows, kind, fa):
    title = SECTIONS["goals" if kind == "goals" else "assists"][1 if fa else 0]
    out = [f"**{_name(code, fa)}**\n{title}\n"]
    medals = ["🥇", "🥈", "🥉"]
    for i, r in enumerate(rows[:15], 1):
        out.append(f"{medals[i-1] if i <= 3 else str(i) + '.'} **{r['name']}** — {r['value']}" + (f"\n   🛡 {r['team']}" if r["team"] else ""))
    if not rows:
        out.append("داده‌ای موجود نیست." if fa else "No data available.")
    return "\n".join(out)[:3900]


def render_summary(info, fa):
    h, a = info["teams"].get("home") or {}, info["teams"].get("away") or {}
    hn, an = (h.get("team") or {}).get("displayName", "?"), (a.get("team") or {}).get("displayName", "?")
    out = [f"⚽ **{hn}** {h.get('score', '')} - {a.get('score', '')} **{an}**",
           f"📌 {info['status'].get('detail', '')}"]
    if info["venue"]:
        out.append(f"🏟 {info['venue']}")
    if info["attendance"]:
        out.append(("👥 تماشاگر: " if fa else "👥 Attendance: ") + f"{info['attendance']:,}")
    if info["events"]:
        out.extend(["", "**" + ("رویدادها" if fa else "Key events") + "**"])
        for clock, kind, text in info["events"][:18]:
            icon = "🟥" if "red" in kind.lower() else "🟨" if "yellow" in kind.lower() else "⚽"
            out.append(f"{icon} {clock} {text}"[:160])
    stats = dict(info["stats"])
    if stats.get("home") and stats.get("away"):
        out.extend(["", "**" + ("آمار" if fa else "Stats") + "**"])
        labels = [("possessionPct", "🔄 Possession %"), ("totalShots", "🎯 Shots"), ("shotsOnTarget", "🥅 On target"),
                  ("wonCorners", "🚩 Corners"), ("foulsCommitted", "⚠️ Fouls"), ("yellowCards", "🟨 Yellow"), ("redCards", "🟥 Red")]
        for key, label in labels:
            hv, av = stats["home"].get(key), stats["away"].get(key)
            if hv is not None and av is not None:
                out.append(f"{label}: {hv} — {av}")
    return "\n".join(out)[:3900]


# ------------------------------------------------------------------- buttons
def _b(owner, label, action):
    return Button.inline(label, data=f"FT:{owner}:{action}")


def _close(owner, fa, back=None):
    row = []
    if back:
        row.append(_b(owner, "↩️ بازگشت" if fa else "↩️ Back", back))
    row.append(_b(owner, "✖️ بستن" if fa else "✖️ Close", "CLOSE"))
    return row


def _home_text(fa):
    return ("⚽ **مرکز فوتبال TNT SELF**\n\n🔴 نتایج زنده · 📊 جدول · 📅 برنامه · 🥅 گلزنان · 📰 اخبار\n✨ یک رقابت را انتخاب کن."
            if fa else "⚽ **TNT SELF · FOOTBALL CENTER**\n\n🔴 Live · 📊 Tables · 📅 Fixtures · 🥅 Scorers · 📰 News\n✨ Pick a competition.")


def _home_buttons(owner, fa):
    items = [_b(owner, f"{v[3]} {v[2 if fa else 1]}", f"L:{c}") for c, v in LEAGUES.items()]
    rows = [items[i:i + 2] for i in range(0, len(items), 2)]
    rows.insert(0, [_b(owner, "🔴 زنده (همه لیگ‌ها)" if fa else "🔴 Live (all leagues)", "LIVE:1"),
                    _b(owner, "📅 امروز (همه)" if fa else "📅 Today (all)", "ALL:1")])
    rows.append(_close(owner, fa))
    return rows


def _league_buttons(owner, fa, code):
    items = [_b(owner, labels[1 if fa else 0], f"S:{code}:{key}:1") for key, labels in SECTIONS.items()]
    rows = [items[i:i + 2] for i in range(0, len(items), 2)]
    rows.append(_close(owner, fa, "BACK"))
    return rows


def _nav(owner, action, page, total):
    row = []
    if page > 1:
        row.append(_b(owner, "◀️", f"{action}:{page-1}"))
    row.append(_b(owner, f"{page}/{total}", "NOOP"))
    if page < total:
        row.append(_b(owner, "▶️", f"{action}:{page+1}"))
    return row


def _match_buttons(owner, chunk, back_action, code, page):
    row, rows = [], []
    for i, m in enumerate(chunk, 1):
        slug = m["slug"] if m["slug"] and m["slug"] != "all" else (_slug(code) if code in LEAGUES else "all")
        key = next((c for c, v in LEAGUES.items() if v[0] == slug), None)
        if key and m["id"]:
            row.append(_b(owner, f"🔎 {i}", f"M:{key}:{m['id']}:{back_action}:{page}"))
    for i in range(0, len(row), 4):
        rows.append(row[i:i + 4])
    return rows


async def _guard(event, owner):
    if int(event.sender_id or 0) != owner:
        await event.answer("⛔ این پنل برای شما نیست." if _fa(event) else "⛔ This panel is not yours.", alert=True)
        return False
    return True


# ------------------------------------------------------------------ handlers
async def _open_panel(event, code=None):
    await event.edit(client.STRINGS["wait"])
    try:
        results = await event.client.inline_query(client.bot.me.username, "Football" + (f" {code}" if code else ""))
        if not results:
            return await event.edit("مرکز فوتبال در دسترس نیست." if _fa(event) else "Football center is unavailable.")
        await results[0].click(event.chat_id, reply_to=event.reply_to_msg_id if event.is_reply else None)
        await event.delete()
    except Exception as exc:
        await event.edit(("خطا در باز کردن فوتبال: " if _fa(event) else "Could not open football: ") + str(exc)[:160])


@client.Command(command="SFoot")
async def getfootballpanel(event):
    await _open_panel(event, None)


@client.Command(command=r"SFoot\s+([A-Za-z0-9]+)")
async def getfootballleague(event):
    code = event.pattern_match.group(1).upper()
    await _open_panel(event, code if code in LEAGUES else None)


@client.Command(command="SLive")
async def football_live_cmd(event):
    fa = _fa(event)
    await event.edit("⏳ در حال دریافت بازی‌های زنده..." if fa else "⏳ Loading live matches...")
    try:
        matches = [m for m in await asyncio.to_thread(fetch_live_global) if m["state"] == "in"]
        if not matches:
            return await event.edit("🔴 الان بازی زنده‌ای نیست." if fa else "🔴 No live matches right now.")
        text = ("🔴 **بازی‌های زنده**" if fa else "🔴 **Live matches**") + f" ({len(matches)})\n\n" + "\n\n".join(_line(m, fa) for m in matches[:25])
        await event.edit(text[:3900])
    except Exception as exc:
        await event.edit(("❌ خطا: " if fa else "❌ Error: ") + str(exc)[:200])


@client.Inline(pattern=r"Football(?:\s+([A-Z0-9]+))?")
async def football_inline(event):
    fa = _fa(event)
    owner = int(getattr(event, "sender_id", 0) or getattr(getattr(event, "query", None), "user_id", 0) or 0)
    code = event.pattern_match.group(1)
    if code in LEAGUES:
        text = f"🏆 **{_name(code, fa)}**\n\n" + ("بخش موردنظر را انتخاب کن." if fa else "Choose a section.")
        buttons = _league_buttons(owner, fa, code)
    else:
        text, buttons = _home_text(fa), _home_buttons(owner, fa)
    await event.answer([event.builder.article("TNT SELF · Football", text=text, buttons=buttons)])


@client.Callback(data=r"^FT:(\d+):L:([A-Z0-9]+)$")
async def football_league(event):
    owner, code = int(event.data_match.group(1)), event.data_match.group(2).decode()
    if not await _guard(event, owner):
        return
    if code not in LEAGUES:
        return await event.answer("League not found.", alert=True)
    fa = _fa(event)
    await event.edit(f"🏆 **{_name(code, fa)}**\n\n" + ("بخش موردنظر را انتخاب کن." if fa else "Choose a section."),
                     buttons=_league_buttons(owner, fa, code))


async def _show(event, owner, code, section, page, fa):
    back = f"L:{code}"
    action = f"S:{code}:{section}"
    buttons = []
    if section == "table":
        text = render_table(code, await asyncio.to_thread(fetch_standings, code), fa)
    elif section in ("goals", "assists"):
        text = render_leaders(code, await asyncio.to_thread(fetch_leaders, code, section), section, fa)
    elif section == "teams":
        teams = await asyncio.to_thread(fetch_teams, code)
        chunk, page, total = _page(teams, page, 20)
        text = f"🛡 **{_name(code, fa)}**\n\n" + "\n".join(f"• {t}" for t in chunk) if chunk else ("تیمی یافت نشد." if fa else "No teams found.")
        buttons.append(_nav(owner, action, page, total))
    elif section == "news":
        news = await asyncio.to_thread(fetch_news, code)
        text = f"📰 **{_name(code, fa)}**\n\n" + "\n\n".join(f"• [{n['title']}]({n['url']})" if n["url"] else f"• {n['title']}" for n in news[:10]) if news else ("خبری یافت نشد." if fa else "No news found.")
    else:
        now = datetime.now(timezone.utc)
        rng = {"today": (now, None), "next": (now, now + timedelta(days=7)), "last": (now - timedelta(days=7), now), "live": (now, None)}[section]
        matches = await asyncio.to_thread(fetch_scoreboard, code, *rng)
        if section == "live":
            matches = [m for m in matches if m["state"] == "in"]
        if section == "last":
            matches = [m for m in matches if m["state"] == "post"][::-1]
        if section == "next":
            matches = [m for m in matches if m["state"] == "pre"]
        chunk, page, total = _page(matches, page)
        head = f"{SECTIONS[section][1 if fa else 0]} · {_name(code, fa)} · {page}/{total}\n\n"
        body = "\n\n".join(f"{i}. " + _line(m, fa) for i, m in enumerate(chunk, 1))
        text = head + (body or ("مسابقه‌ای پیدا نشد." if fa else "No matches found."))
        buttons.extend(_match_buttons(owner, chunk, action.replace(":", "~"), code, page))
        buttons.append(_nav(owner, action, page, total))
    buttons.append(_close(owner, fa, back))
    await event.edit(text[:3900], buttons=buttons, link_preview=False)


@client.Callback(data=r"^FT:(\d+):S:([A-Z0-9]+):([a-z]+):(\d+)$")
async def football_section(event):
    owner, code = int(event.data_match.group(1)), event.data_match.group(2).decode()
    section, page = event.data_match.group(3).decode(), int(event.data_match.group(4))
    if not await _guard(event, owner):
        return
    fa = _fa(event)
    if code not in LEAGUES or section not in SECTIONS:
        return await event.answer("Invalid selection.", alert=True)
    await event.answer("⏳")
    try:
        await _show(event, owner, code, section, page, fa)
    except Exception as exc:
        client.LOGS.warning("Football section failed: %s", exc)
        await event.edit(("❌ دریافت اطلاعات ناموفق بود؛ کمی بعد دوباره تلاش کن.\n" if fa else "❌ Could not load data; try again shortly.\n") + str(exc)[:200],
                         buttons=[_close(owner, fa, f"L:{code}")])


@client.Callback(data=r"^FT:(\d+):(LIVE|ALL):(\d+)$")
async def football_global(event):
    owner, mode, page = int(event.data_match.group(1)), event.data_match.group(2).decode(), int(event.data_match.group(3))
    if not await _guard(event, owner):
        return
    fa = _fa(event)
    await event.answer("⏳")
    try:
        matches = await asyncio.to_thread(fetch_live_global)
        if mode == "LIVE":
            matches = [m for m in matches if m["state"] == "in"]
        chunk, page, total = _page(matches, page, 6)
        head = ("🔴 **بازی‌های زنده**" if mode == "LIVE" and fa else "🔴 **Live matches**" if mode == "LIVE" else
                "📅 **همه بازی‌های امروز**" if fa else "📅 **All matches today**") + f" · {page}/{total}\n\n"
        body = "\n\n".join(f"{i}. " + _line(m, fa) for i, m in enumerate(chunk, 1))
        empty = "الان بازی زنده‌ای نیست." if fa else "No live matches right now."
        buttons = _match_buttons(owner, chunk, mode, "", page)
        buttons.append(_nav(owner, mode, page, total))
        buttons.append(_close(owner, fa, "BACK"))
        await event.edit((head + (body or empty))[:3900], buttons=buttons)
    except Exception as exc:
        await event.edit(("❌ خطا: " if fa else "❌ Error: ") + str(exc)[:200], buttons=[_close(owner, fa, "BACK")])


@client.Callback(data=r"^FT:(\d+):M:([A-Z0-9]+):(\d+):([A-Za-z0-9~]+):(\d+)$")
async def football_match(event):
    owner, code, eid = int(event.data_match.group(1)), event.data_match.group(2).decode(), event.data_match.group(3).decode()
    back = event.data_match.group(4).decode().replace("~", ":") + ":" + event.data_match.group(5).decode()
    if not await _guard(event, owner):
        return
    fa = _fa(event)
    await event.answer("⏳")
    try:
        info = await asyncio.to_thread(fetch_summary, _slug(code), eid)
        await event.edit(render_summary(info, fa), buttons=[[_b(owner, "🔄", event.data.decode().split(":", 2)[2])], _close(owner, fa, back)])
    except Exception as exc:
        await event.edit(("❌ جزئیات بازی در دسترس نیست: " if fa else "❌ Match details unavailable: ") + str(exc)[:200], buttons=[_close(owner, fa, back)])


@client.Callback(data=r"^FT:(\d+):BACK$")
async def football_back(event):
    owner = int(event.data_match.group(1))
    if await _guard(event, owner):
        fa = _fa(event)
        await event.edit(_home_text(fa), buttons=_home_buttons(owner, fa))


@client.Callback(data=r"^FT:(\d+):NOOP$")
async def football_noop(event):
    await event.answer()


@client.Callback(data=r"^FT:(\d+):CLOSE$")
async def football_close(event):
    if await _guard(event, int(event.data_match.group(1))):
        await event.edit("✦ مرکز فوتبال بسته شد." if _fa(event) else "✦ Football center closed.")
