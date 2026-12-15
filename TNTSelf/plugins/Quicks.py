from TNTSelf import client, LOGS
from TNTSelf.compat import Button
from pyrogram import raw
import asyncio
import json
import os
import random
import re
import secrets
import time

__NAME__ = "Quick"
__INFO__ = {
    "Help": "To Setting Your Quicks Answers!",
    "Commands": {
        "{CMD}Quick <On-Off>": {
            "Help": "To Turn On-Off Quicks"
        },
        "{CMD}AddQuick '<CMD>' <Answers>": {
            "Help": "To Add Quick To Quicks ( Use , To Split Answers, Enable Variables In Panel: name first last username id chat date time count reply text )",
            "Input": {
                "<CMD>": "Command For Quick",
                "<Answers>": "Answers For Quick"
            }
        },
        "{CMD}AddQuick <CMD>": {
            "Help": "To Add Media Quick To Quicks",
            "Input": {
                "<CMD>": "Command For Quick"
            },
            "Reply": [
                "Message",
                "Media"
            ]
        },
        "{CMD}DelQuick <CMD>": {
            "Help": "To Delete Quick From Quicks",
            "Input": {
                "<CMD>": "Command For Quick"
            }
        },
        "{CMD}GetQuick <CMD>": {
            "Help": "To Getting Quick From Quicks",
            "Input": {
                "<CMD>": "Command For Quick"
            }
        },
        "{CMD}EditQuick <CMD>": {
            "Help": "To Open Settings Panel Of Saved Quick Again",
            "Input": {
                "<CMD>": "Command For Quick"
            }
        },
        "{CMD}PauseQuick <CMD>": {
            "Help": "To Pause Or Resume All Quicks Of This Command",
            "Input": {
                "<CMD>": "Command For Quick"
            }
        },
        "{CMD}QuickCooldown <CMD> <Seconds>": {
            "Help": "To Set Cooldown (Per Chat) For Quicks Of This Command ( 0 = Off )",
            "Input": {
                "<CMD>": "Command For Quick",
                "<Seconds>": "Cooldown Seconds ( 0 - 86400 )"
            }
        },
        "{CMD}QuickStats": {
            "Help": "To Getting Quicks Usage Statistics"
        },
        "{CMD}QuickList": {
            "Help": "To Getting Quicks List"
        },
        "{CMD}ExportQuicks": {
            "Help": "To Export All Quicks As JSON File"
        },
        "{CMD}ImportQuicks": {
            "Help": "To Import Quicks From JSON File ( Merge )",
            "Reply": [
                "Document"
            ]
        },
        "{CMD}CleanQuickList": {
            "Help": "To Cleaning Quicks List"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Quicks Mode Has Been {}!**",
    "notin": "**{STR} The Command** ( `{}` ) **Not In Quicks Command Lists!**",
    "quickpage": "**{STR} Select And Setting This Quick Answer:**\n\n**Command:** ( `{}` )\n**Answer:** ( `{}` )",
    "setquick": "**{STR} The {} Setting Was Set To** ( `{}` )",
    "savequick": "**{STR} The Quick Answer Was Saved!**\n\n**{STR} Person:** ( `{}` )\n**{STR} Where:** ( `{}` )\n**{STR} Type:** ( `{}` )\n**{STR} Find:** ( `{}` )\n**{STR} Sleep:** ( `{}` )\n**{STR} Case:** ( `{}` )\n**{STR} Cooldown:** ( `{}` )\n**{STR} Variables:** ( `{}` )\n\n**{STR} Command:** ( `{}` )\n\n**{STR} Answer(s):** ( `{}` )",
    "delquick": "**{STR} The Quick** ( `{}` ) **From List** ( `{} -> {} -> {}` ) **Has Been Deleted!**",
    "getquick": "**{STR} Command:** ( `{}` )\n\n**{STR} Answer(s):** ( `{}` )\n\n**{STR} Person:** ( `{}` )\n**{STR} Where:** ( `{}` )\n**{STR} Type:** ( `{}` )\n**{STR} Find:** ( `{}` )\n**{STR} Sleep:** ( `{}` )\n**{STR} Case:** ( `{}` )\n**{STR} Cooldown:** ( `{}` )\n**{STR} Variables:** ( `{}` )\n**{STR} Hits:** ( `{}` )\n**{STR} Status:** ( `{}` )",
    "listdel": "**{STR} Choose From Which List You Want** ( `{}` ) **Quick Answer To Be Deleted:**",
    "quicklist": "**{STR} Select Each Quick Answer To View Its Information:**\n\n**{STR} Quicks Count:** ( `{}` )",
    "allempty": "**{STR} The Quicks List Is Already Empty!**",
    "cleanquick": "**{STR} The Quicks List Was Cleaned!**",
    "empty": "**{STR} The Quicks List Is Empty!**",
    "paused": "**{STR} The Quick** ( `{}` ) **Has Been {}!** ( `{}` Quick(s) )",
    "cooldown": "**{STR} The Cooldown Of Quick** ( `{}` ) **Was Set To** ( `{}` ) **Seconds!**",
    "badcooldown": "**{STR} The Cooldown Must Be A Number Between 0 And 86400!**",
    "stats": "**{STR} Quicks Statistics:**\n\n**{STR} Total:** ( `{}` )\n**{STR} Active:** ( `{}` )\n**{STR} Paused:** ( `{}` )\n**{STR} Total Hits:** ( `{}` )\n\n**{STR} Top Quicks:**\n{}",
    "exported": "**{STR} The Quicks Were Exported!** ( `{}` )",
    "imported": "**{STR} The Quicks Were Imported!** ( `{}` Added - `{}` Skipped )",
    "badfile": "**{STR} The File Is Not A Valid Quicks Export!**",
    "needfile": "**{STR} Please Reply To The Exported JSON File!**",
    "badregex": "**{STR} Invalid Regex Pattern:** ( `{}` )",
}

# --------------------------------------------------------------------------
# Constants / helpers
# --------------------------------------------------------------------------
MAX_SLEEP = 60.0
FINDERS = {"Yes": "Contains", "No": "Exact", "Start": "Starts", "Regex": "Regex"}
DEFAULTS = {
    "Person": "Sudo", "Where": "All", "Type": "Normal", "Finder": "Yes", "Sleep": 0,
    "Case": "No", "Cooldown": 0, "Vars": "No", "Paused": False, "Hits": 0,
    "Reply": None, "chatid": None, "DO": False,
}
COOLDOWNS = [0, 5, 10, 30, 60, 300, 3600]
_last_hit = {}
_regex_cache = {}


def _sleep_seconds(value):
    """Safe replacement for eval(): stored values are numeric button choices."""
    try:
        return min(max(float(value), 0.0), MAX_SLEEP)
    except (TypeError, ValueError):
        return 0.0


def _num(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def norm(info):
    """Fill missing keys so quicks saved by the old version keep working."""
    for key, value in DEFAULTS.items():
        info.setdefault(key, value)
    return info


def get_quicks(db):
    return db.get_key("QUICK_LIST") or {}


def split_answers(text):
    return [a for a in str(text).split(",")] if text is not None else []


def match_text(info, text):
    """Return True if the message text triggers this quick."""
    cmd = info["Command"]
    mode = info.get("Finder", "Yes")
    if mode == "Regex":
        flags = 0 if info.get("Case") == "Yes" else re.IGNORECASE
        key = (cmd, flags)
        if key not in _regex_cache:
            try:
                _regex_cache[key] = re.compile(cmd, flags)
            except re.error:
                _regex_cache[key] = None
        rx = _regex_cache[key]
        return bool(rx and rx.search(text[:4096]))
    if info.get("Case") != "Yes":
        cmd, text = cmd.lower(), text.lower()
    if mode == "No":
        return text == cmd
    if mode == "Start":
        return text.startswith(cmd)
    return cmd in text


def cooldown_ok(quick, info, chat_id):
    cd = _num(info.get("Cooldown"))
    if cd <= 0:
        return True
    now = time.monotonic()
    key = (quick, chat_id)
    if now - _last_hit.get(key, -1e12) < cd:
        return False
    _last_hit[key] = now
    if len(_last_hit) > 5000:
        for k in [k for k, v in _last_hit.items() if now - v > 86400]:
            _last_hit.pop(k, None)
    return True


async def render(event, info, text):
    """Replace {name} style variables when the quick has Vars enabled."""
    if info.get("Vars") != "Yes" or not isinstance(text, str) or "{" not in text:
        return text
    sender = None
    try:
        sender = await event.get_sender()
    except Exception:
        pass
    first = getattr(sender, "first_name", None) or ""
    last = getattr(sender, "last_name", None) or ""
    username = getattr(sender, "username", None) or ""
    reply = ""
    try:
        if event.is_reply:
            rm = event.reply_message
            reply = (rm.text or "") if rm else ""
    except Exception:
        pass
    now = time.localtime()
    values = {
        "{name}": f"{first} {last}".strip(),
        "{first}": first,
        "{last}": last,
        "{username}": f"@{username}" if username else "",
        "{id}": str(event.sender_id or ""),
        "{chat}": str(event.chat_id or ""),
        "{date}": time.strftime("%Y-%m-%d", now),
        "{time}": time.strftime("%H:%M:%S", now),
        "{count}": str(int(info.get("Hits", 0)) + 1),
        "{reply}": reply,
        "{text}": event.text or "",
    }
    for key, value in values.items():
        text = text.replace(key, value)
    return text


def should_run(event, info):
    person = info["Person"]
    if person == "Sudo" and not event.is_sudo and not event.is_ch:
        return False
    if person == "Others" and event.is_sudo:
        return False
    if person.startswith("USER") and event.sender_id != int(person.replace("USER", "")):
        return False
    where = info["Where"]
    if where != "All":
        if where == "Groups" and not event.is_group:
            return False
        if where == "Pv" and not event.is_private:
            return False
        if where.startswith("CHAT") and event.chat_id != int(where.replace("CHAT", "")):
            return False
    return True


async def run_quick(event, info):
    sudo = info["Person"] == "Sudo"
    kind = info["Type"]
    answers = info["Answers"]
    sleep = _sleep_seconds(info["Sleep"])

    async def say(text, target=None):
        text = await render(event, info, text)
        if sudo:
            return await event.respond(text)
        return await (target or event).reply(text)

    if kind == "Normal":
        if sudo:
            await event.delete()
        await say(answers)
    elif kind == "Random":
        choice = random.choice(split_answers(answers))
        if sudo:
            await event.edit(await render(event, info, choice))
        else:
            await event.reply(await render(event, info, choice))
    elif kind == "Multi":
        if sudo:
            await event.delete()
        for answer in split_answers(answers):
            await say(answer)
            await asyncio.sleep(sleep)
    elif kind == "Edit":
        parts = split_answers(answers)
        target = event
        if not sudo:
            target = await event.reply(await render(event, info, parts[0]))
            parts = parts[1:]
            if not parts:
                return
            await asyncio.sleep(sleep)
        for answer in parts:
            await target.edit(await render(event, info, answer))
            await asyncio.sleep(sleep)
    elif kind == "Media":
        getmsg = await event.client.get_messages(int(answers["chat_id"]), ids=int(answers["msg_id"]))
        if sudo:
            await event.delete()
            await event.client.send_copy(event.chat_id, getmsg)
        else:
            await event.client.send_copy(event.chat_id, getmsg, reply_to=event.id)
    elif kind == "Draft":
        if sudo:
            await event.delete()
        text = await render(event, info, answers)
        await event.client.invoke(raw.functions.messages.SaveDraft(peer=await event.client.resolve_peer(event.chat_id), message=text))


def status_of(info):
    if not info["DO"]:
        return "Unsaved"
    return "Paused" if info["Paused"] else "Active"


def fmt_args(info, answers):
    return (info["Command"], answers, info["Person"], info["Where"], info["Type"], FINDERS.get(info["Finder"], info["Finder"]),
            info["Sleep"], info["Case"], info["Cooldown"], info["Vars"], info["Hits"], status_of(info))


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------
@client.Command(command="Quick (On|Off)")
async def quickmode(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("QUICK_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))


@client.Command(onlysudo=False, allowedits=False, checkCmd=True)
async def quicksupdate(event):
    if not event.text:
        return
    if (event.client.DB.get_key("QUICK_MODE") or "ON") == "OFF":
        return
    quicks = get_quicks(event.client.DB)
    if not quicks:
        return
    changed = False
    for quick, info in list(quicks.items()):
        norm(info)
        if not info["DO"] or info["Paused"]:
            continue
        try:
            if not match_text(info, event.text) or not should_run(event, info):
                continue
        except Exception:
            continue
        if event.checkSpam():
            return
        if not cooldown_ok(quick, info, event.chat_id):
            continue
        try:
            await run_quick(event, info)
        except Exception as e:
            LOGS.error(f"Quick {quick} failed: {e}")
            continue
        info["Hits"] = int(info["Hits"]) + 1
        changed = True
    if changed:
        # re-read to avoid overwriting edits made while answers were being sent
        fresh = get_quicks(event.client.DB)
        for quick, info in quicks.items():
            if quick in fresh:
                fresh[quick]["Hits"] = info["Hits"]
        event.client.DB.set_key("QUICK_LIST", fresh)


def get_buttons(event, quick):
    buttons = []
    Quicks = get_quicks(event.user.DB)
    info = norm(Quicks[quick])
    on, off = client.STRINGS["inline"]["On"], client.STRINGS["inline"]["Off"]

    def section(title, items, selected, key, per_row):
        row = [[Button.inline(title, data="Empty")]]
        btns = []
        for label, value in items:
            mark = on if selected(value) else off
            btns.append(Button.inline(f"{label} {mark}", data=f"SetQuick:{key}:{quick}:{value}"))
        return row + list(client.functions.chunks(btns, per_row))

    persons = [("Sudo", "Sudo"), ("Others", "Others")]
    if info["Reply"]:
        persons.append(("Replyed User", f"USER{info['Reply']}"))
    buttons += section("🙎 Person : ⤵️", persons, lambda v: info["Person"] == v, "Person", 2)
    wheres = [("All", "All"), ("Pv", "Pv"), ("Groups", "Groups"), ("Here", f"CHAT{info['chatid']}")]
    buttons += section("🛸 Place : ⤵️", wheres, lambda v: info["Where"] == v, "Where", 2)
    multi = len(split_answers(info["Answers"])) > 1 if info["Type"] != "Media" else False
    if info["Type"] != "Media":
        types = ["Normal", "Multi", "Edit", "Random", "Draft"] if multi else ["Normal", "Draft"]
        buttons += section("💡 Type : ⤵️", [(t, t) for t in types], lambda v: info["Type"] == v, "Type", 3)
    buttons += section("🔎 Find : ⤵️", [(l, v) for v, l in FINDERS.items()], lambda v: info["Finder"] == v, "Finder", 2)
    buttons += section("🔠 Case Sensitive : ⤵️", [("Yes", "Yes"), ("No", "No")], lambda v: info["Case"] == v, "Case", 2)
    if info["Type"] != "Media":
        buttons += section("🧩 Variables : ⤵️", [("Yes", "Yes"), ("No", "No")], lambda v: info["Vars"] == v, "Vars", 2)
    if multi and info["Type"] != "Media":
        sleeps = [0, 0.2, 0.5, 1, 1.5, 2, 3, 4, 5]
        buttons += section("💤 Sleep : ⤵️", [(s, s) for s in sleeps], lambda v: str(info["Sleep"]) == str(v), "Sleep", 3)
    buttons += section("⏳ Cooldown : ⤵️", [(f"{c}s", c) for c in COOLDOWNS], lambda v: str(info["Cooldown"]) == str(v), "Cooldown", 4)
    buttons.append([Button.inline("📥 Save ✅", data=f"SaveQuick:{quick}"), Button.inline(client.STRINGS["inline"]["Delete"], data=f"DelQuick:{quick}")])
    return buttons


async def _new_quick(event, cmd, answers, qtype):
    cmd = cmd.strip()
    if not cmd:
        return None
    quicks = get_quicks(event.client.DB)
    QName = f"Quick-{secrets.token_hex(nbytes=5)}"
    replyuser = event.reply_message.sender_id if event.is_reply else None
    info = dict(DEFAULTS)
    info.update({"Command": cmd, "Answers": answers, "chatid": event.chat_id, "Reply": replyuser, "Type": qtype})
    quicks[QName] = info
    event.client.DB.set_key("QUICK_LIST", quicks)
    return QName


async def _open_page(event, QName):
    res = await event.client.inline_query(client.bot.me.username, f"QuickPage:{QName}")
    if event.is_reply:
        await res[0].click(event.chat_id, reply_to=event.reply_message.id)
    else:
        await res[0].click(event.chat_id)
    await event.delete()


@client.Command(command="AddQuick \'([\\s\\S]*)\' ([\\s\\S]*)")
async def addquick(event):
    await event.edit(client.STRINGS["wait"])
    cmd = event.pattern_match.group(1)[:50]
    answers = event.pattern_match.group(2)[:1000]
    QName = await _new_quick(event, cmd, answers, "Normal")
    if not QName:
        return await event.edit(client.getstrings(STRINGS)["notin"].format(cmd))
    await _open_page(event, QName)


@client.Command(command="AddQuick ([^\x27][\\s\\S]*)")
async def addmediaquick(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply():
        return await event.edit(reply)
    cmd = event.pattern_match.group(1)[:50]
    info = await event.reply_message.save()
    QName = await _new_quick(event, cmd, info, "Media")
    if not QName:
        return await event.edit(client.getstrings(STRINGS)["notin"].format(cmd))
    await _open_page(event, QName)


def _find(event, cmd, only_saved=False):
    quicks = get_quicks(event.client.DB)
    return quicks, [q for q, i in quicks.items() if i["Command"] == cmd and (i.get("DO") or not only_saved)]


@client.Command(command="DelQuick ([\\s\\S]*)")
async def delquick(event):
    await event.edit(client.STRINGS["wait"])
    command = event.pattern_match.group(1)
    _, found = _find(event, command)
    if not found:
        return await event.edit(client.getstrings(STRINGS)["notin"].format(command))
    res = await event.client.inline_query(client.bot.me.username, f"QuickDel:{command}")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Command(command="GetQuick (.*)")
async def getquick(event):
    await event.edit(client.STRINGS["wait"])
    cmd = event.pattern_match.group(1)
    quicks, found = _find(event, cmd)
    if not found:
        return await event.edit(client.getstrings(STRINGS)["notin"].format(cmd))
    for squick in found:
        info = norm(quicks[squick])
        if info["Type"] == "Media":
            msg = await event.client.get_messages(int(info["Answers"]["chat_id"]), ids=int(info["Answers"]["msg_id"]))
            send = await event.client.send_copy(event.chat_id, msg)
            await send.reply(client.getstrings(STRINGS)["getquick"].format(*fmt_args(info, "Replied Message")))
        else:
            await event.respond(client.getstrings(STRINGS)["getquick"].format(*fmt_args(info, info["Answers"])))
    await event.delete()


@client.Command(command="EditQuick ([\\s\\S]*)")
async def editquick(event):
    await event.edit(client.STRINGS["wait"])
    cmd = event.pattern_match.group(1)
    _, found = _find(event, cmd)
    if not found:
        return await event.edit(client.getstrings(STRINGS)["notin"].format(cmd))
    res = await event.client.inline_query(client.bot.me.username, f"QuickPage:{found[0]}")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Command(command="PauseQuick ([\\s\\S]*)")
async def pausequick(event):
    await event.edit(client.STRINGS["wait"])
    cmd = event.pattern_match.group(1)
    quicks, found = _find(event, cmd)
    if not found:
        return await event.edit(client.getstrings(STRINGS)["notin"].format(cmd))
    # if any is active -> pause all, else resume all
    pause = any(not norm(quicks[q])["Paused"] for q in found)
    for q in found:
        quicks[q]["Paused"] = pause
    event.client.DB.set_key("QUICK_LIST", quicks)
    await event.edit(client.getstrings(STRINGS)["paused"].format(cmd, "Paused" if pause else "Resumed", len(found)))


@client.Command(command="QuickCooldown '([\\s\\S]*)' (\\d+)")
async def quickcooldown(event):
    await event.edit(client.STRINGS["wait"])
    cmd = event.pattern_match.group(1)
    secs = int(event.pattern_match.group(2))
    if secs > 86400:
        return await event.edit(client.getstrings(STRINGS)["badcooldown"])
    quicks, found = _find(event, cmd)
    if not found:
        return await event.edit(client.getstrings(STRINGS)["notin"].format(cmd))
    for q in found:
        quicks[q]["Cooldown"] = secs
    event.client.DB.set_key("QUICK_LIST", quicks)
    await event.edit(client.getstrings(STRINGS)["cooldown"].format(cmd, secs))


@client.Command(command="QuickCooldown ([^\\s']+) (\\d+)")
async def quickcooldown2(event):
    await event.edit(client.STRINGS["wait"])
    cmd = event.pattern_match.group(1)
    secs = int(event.pattern_match.group(2))
    if secs > 86400:
        return await event.edit(client.getstrings(STRINGS)["badcooldown"])
    quicks, found = _find(event, cmd)
    if not found:
        return await event.edit(client.getstrings(STRINGS)["notin"].format(cmd))
    for q in found:
        quicks[q]["Cooldown"] = secs
    event.client.DB.set_key("QUICK_LIST", quicks)
    await event.edit(client.getstrings(STRINGS)["cooldown"].format(cmd, secs))


@client.Command(command="QuickStats")
async def quickstats(event):
    await event.edit(client.STRINGS["wait"])
    quicks = get_quicks(event.client.DB)
    if not quicks:
        return await event.edit(client.getstrings(STRINGS)["empty"])
    for i in quicks.values():
        norm(i)
    active = sum(1 for i in quicks.values() if i["DO"] and not i["Paused"])
    paused = sum(1 for i in quicks.values() if i["DO"] and i["Paused"])
    total_hits = sum(int(i["Hits"]) for i in quicks.values())
    top = sorted(quicks.values(), key=lambda i: int(i["Hits"]), reverse=True)[:5]
    lines = "\n".join(f"{n}. ( `{i['Command']}` ) - `{i['Hits']}`" for n, i in enumerate(top, 1)) or "-"
    await event.edit(client.getstrings(STRINGS)["stats"].format(len(quicks), active, paused, total_hits, lines))


@client.Command(command="QuickList")
async def quicklist(event):
    await event.edit(client.STRINGS["wait"])
    if not get_quicks(event.client.DB):
        return await event.edit(client.getstrings(STRINGS)["empty"])
    res = await event.client.inline_query(client.bot.me.username, "QuickList")
    await res[0].click(event.chat_id, reply_to=event.id)
    await event.delete()


@client.Command(command="ExportQuicks")
async def exportquicks(event):
    await event.edit(client.STRINGS["wait"])
    quicks = {q: i for q, i in get_quicks(event.client.DB).items() if i.get("DO")}
    if not quicks:
        return await event.edit(client.getstrings(STRINGS)["empty"])
    path = os.path.join(str(event.client.PATH), f"Quicks-{secrets.token_hex(3)}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"TNTSelfQuicks": 1, "Quicks": quicks}, f, ensure_ascii=False, indent=1)
    try:
        await event.client.send_file(event.chat_id, path, caption=client.getstrings(STRINGS)["exported"].format(len(quicks)), force_document=True)
    finally:
        os.remove(path)
    await event.delete()


@client.Command(command="ImportQuicks")
async def importquicks(event):
    await event.edit(client.STRINGS["wait"])
    if not event.is_reply or not event.reply_message.document:
        return await event.edit(client.getstrings(STRINGS)["needfile"])
    path = await event.reply_message.download_media(file=str(event.client.PATH))
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return await event.edit(client.getstrings(STRINGS)["badfile"])
    finally:
        try:
            os.remove(path)
        except Exception:
            pass
    imported = data.get("Quicks") if isinstance(data, dict) else None
    if not isinstance(imported, dict):
        return await event.edit(client.getstrings(STRINGS)["badfile"])
    quicks = get_quicks(event.client.DB)
    added = skipped = 0
    for info in imported.values():
        ok = isinstance(info, dict) and isinstance(info.get("Command"), str) and "Answers" in info
        ok = ok and info.get("Type") in ("Normal", "Multi", "Edit", "Random", "Media", "Draft")
        if not ok:
            skipped += 1
            continue
        clean = dict(DEFAULTS)
        clean.update({k: v for k, v in info.items() if k in DEFAULTS or k in ("Command", "Answers")})
        clean["DO"], clean["Hits"] = True, 0
        quicks[f"Quick-{secrets.token_hex(nbytes=5)}"] = clean
        added += 1
    event.client.DB.set_key("QUICK_LIST", quicks)
    await event.edit(client.getstrings(STRINGS)["imported"].format(added, skipped))


@client.Command(command="CleanQuickList")
async def cleanquicklist(event):
    await event.edit(client.STRINGS["wait"])
    if not get_quicks(event.client.DB):
        return await event.edit(client.getstrings(STRINGS)["allempty"])
    event.client.DB.del_key("QUICK_LIST")
    await event.edit(client.getstrings(STRINGS)["cleanquick"])


# --------------------------------------------------------------------------
# Inline panels
# --------------------------------------------------------------------------
def _answer_text(info):
    return info["Answers"] if info["Type"] != "Media" else "Media"


@client.Inline(pattern="QuickPage\\:(.*)")
async def quickpage(event):
    quick = str(event.pattern_match.group(1))
    info = norm(get_quicks(event.user.DB)[quick])
    text = client.getstrings(STRINGS)["quickpage"].format(info["Command"], _answer_text(info))
    await event.answer([event.builder.article("TNTSelf - Quick Page", text=text, buttons=get_buttons(event, quick))])


@client.Callback(data="SetQuick\\:(.*)\\:(.*)\\:(.*)")
async def setqucik(event):
    Mode = event.data_match.group(1).decode('utf-8')
    quick = event.data_match.group(2).decode('utf-8')
    change = event.data_match.group(3).decode('utf-8')
    if Mode not in ("Person", "Where", "Type", "Finder", "Case", "Vars", "Sleep", "Cooldown"):
        return
    quicks = get_quicks(event.user.DB)
    if quick not in quicks:
        return
    info = norm(quicks[quick])
    if Mode == "Finder" and change == "Regex":
        try:
            re.compile(info["Command"])
        except re.error:
            return await event.answer(client.getstrings(STRINGS)["badregex"].format(info["Command"])[:190].replace("*", "").replace("`", ""), alert=True)
    info[Mode] = change
    event.user.DB.set_key("QUICK_LIST", quicks)
    settext = client.getstrings(STRINGS)["setquick"].format(Mode, change)
    lasttext = client.getstrings(STRINGS)["quickpage"].format(info["Command"], _answer_text(info))
    await event.edit(text=settext + "\n\n" + lasttext, buttons=get_buttons(event, quick))


@client.Callback(data="SaveQuick\\:(.*)")
async def savequcik(event):
    quick = event.data_match.group(1).decode('utf-8')
    quicks = get_quicks(event.user.DB)
    if quick not in quicks:
        return
    info = norm(quicks[quick])
    info["DO"] = True
    event.user.DB.set_key("QUICK_LIST", quicks)
    text = client.getstrings(STRINGS)["savequick"].format(
        info["Person"], info["Where"], info["Type"], FINDERS.get(info["Finder"], info["Finder"]), info["Sleep"],
        info["Case"], info["Cooldown"], info["Vars"], info["Command"], _answer_text(info))
    await event.edit(text=text)


@client.Inline(pattern="QuickDel\\:(.*)")
async def inlinedelquick(event):
    command = str(event.pattern_match.group(1))
    text = client.getstrings(STRINGS)["listdel"].format(command)
    quicks = get_quicks(event.user.DB)
    buttons = []
    for quick, info in quicks.items():
        if command == info["Command"] and info.get("DO"):
            norm(info)
            name = f'( {info["Person"]} ) - ( {info["Where"]} ) - ( {info["Type"]} )'
            buttons.append([Button.inline(name, data=f"DelQuick:{quick}")])
    await event.answer([event.builder.article("TNTSelf - Del Quick", text=text, buttons=buttons)])


@client.Callback(data="DelQuick\\:(.*)")
async def delqucik(event):
    quick = event.data_match.group(1).decode('utf-8')
    quicks = get_quicks(event.user.DB)
    if quick not in quicks:
        return await event.edit(text=client.getstrings(STRINGS)["empty"])
    info = norm(quicks[quick])
    text = client.getstrings(STRINGS)["delquick"].format(info["Command"], info["Person"], info["Where"], info["Type"])
    await event.edit(text=text)
    del quicks[quick]
    event.user.DB.set_key("QUICK_LIST", quicks)


def _list_button(quick, info, page):
    norm(info)
    flag = "" if info["DO"] and not info["Paused"] else ("⏸ " if info["DO"] else "📝 ")
    name = f'{flag}[ {info["Command"]} ] ( {info["Person"]} ) - ( {info["Where"]} ) - ( {info["Type"]} )'
    return [Button.inline(name, data=f"ViweQuick:{quick}:{page}")]


@client.Inline(pattern="QuickList")
async def inlinequicklist(event):
    quicks = get_quicks(event.user.DB)
    text = client.getstrings(STRINGS)["quicklist"].format(len(quicks))
    buttons = [_list_button(q, quicks[q], 1) for q in list(quicks)[:10]]
    if len(quicks) > 10:
        buttons.append([Button.inline(client.STRINGS["inline"]["Next"], data="QuickListPage:2")])
    await event.answer([event.builder.article("TNTSelf - List Quick", text=text, buttons=buttons)])


@client.Callback(data="QuickListPage\\:(.*)")
async def listquickspage(event):
    page = max(int(event.data_match.group(1).decode('utf-8')), 1)
    quicks = get_quicks(event.user.DB)
    text = client.getstrings(STRINGS)["quicklist"].format(len(quicks))
    qcount = page * 10
    buttons = [_list_button(q, quicks[q], page) for q in list(quicks)[qcount - 10:qcount]]
    pbts = []
    if page != 1:
        pbts.append(Button.inline(client.STRINGS["inline"]["BackPage"], data=f"QuickListPage:{page - 1}"))
    if len(quicks) > qcount:
        pbts.append(Button.inline(client.STRINGS["inline"]["NextPage"], data=f"QuickListPage:{page + 1}"))
    if pbts:
        buttons.append(pbts)
    await event.edit(text=text, buttons=buttons)


@client.Callback(data="ViweQuick\\:(.*)\\:(.*)")
async def viewquicks(event):
    quick = str(event.data_match.group(1).decode('utf-8'))
    page = str(event.data_match.group(2).decode('utf-8'))
    quicks = get_quicks(event.user.DB)
    if quick not in quicks:
        return await event.edit(text=client.getstrings(STRINGS)["empty"])
    info = norm(quicks[quick])
    text = client.getstrings(STRINGS)["getquick"].format(*fmt_args(info, _answer_text(info)))
    pause_label = "▶️ Resume" if info["Paused"] else "⏸ Pause"
    buttons = [
        [Button.inline(pause_label, data=f"PauseQuickBtn:{quick}:{page}"), Button.inline(client.STRINGS["inline"]["Delete"], data=f"DelQuick:{quick}")],
        [Button.inline(client.STRINGS["inline"]["Back"], data=f"QuickListPage:{page}")],
    ]
    await event.edit(text=text, buttons=buttons)


@client.Callback(data="PauseQuickBtn\\:(.*)\\:(.*)")
async def pausequickbtn(event):
    quick = event.data_match.group(1).decode('utf-8')
    quicks = get_quicks(event.user.DB)
    if quick not in quicks:
        return
    info = norm(quicks[quick])
    info["Paused"] = not info["Paused"]
    event.user.DB.set_key("QUICK_LIST", quicks)
    await viewquicks(event)
