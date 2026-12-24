import os, re, secrets
from urllib.parse import quote
import aiohttp
from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions.strings import themed

__NAME__="Github"
__INFO__={"Help":"Search GitHub Repositories, Inspect Repositories/Users And Download Source Archives.","Commands":{"{CMD}GitSearch <Query>":{"Help":"Search Repositories."},"{CMD}GitRepo <Owner/Repo>":{"Help":"Show Repository Details."},"{CMD}GitUser <Username>":{"Help":"Show GitHub User Profile."},"{CMD}GitDown <Owner/Repo or Link>":{"Help":"Choose A Branch From Buttons And Get Its ZIP With Full Repository Info."},"{CMD}GitDown <Owner/Repo> <Branch>":{"Help":"Download The ZIP Of One Branch Directly."}}}
client.HELP.update({__NAME__:__INFO__})
API="https://api.github.com"
HEAD={"Accept":"application/vnd.github+json","User-Agent":"TNTSelf"}
async def _get(url):
    timeout=aiohttp.ClientTimeout(total=18)
    async with aiohttp.ClientSession(timeout=timeout,headers=HEAD) as s:
        async with s.get(url,allow_redirects=True) as r:
            if r.status==404: return None
            r.raise_for_status()
            return await r.json(content_type=None)
def _repo(text):
    m=re.search(r"(?:github\.com/)?([\w.-]+)/([\w.-]+)",text.strip())
    return (m.group(1),m.group(2).removesuffix(".git")) if m else (None,None)

@client.Command(command=r"GitRepo\s+(.+)")
async def gitrepo(event):
    await event.edit(client.STRINGS["wait"])
    owner,repo=_repo(event.pattern_match.group(1))
    if not owner:return await event.edit("**֍ Usage: GitRepo Owner/Repository**")
    try:
        d=await _get(f"{API}/repos/{owner}/{repo}")
        if not d:return await event.edit("**֍ Repository Not Found Or It Is Private.**")
        text=(f"**֍ {d['full_name']}**\n\n**֍ Stars:** **{d['stargazers_count']:,}** · 🍴 Forks: **{d['forks_count']:,}**\n"
              f"👁 Watchers: **{d['watchers_count']:,}** · 🐛 Issues: **{d['open_issues_count']:,}**\n"
              f"🌿 Branch: `{d['default_branch']}` · 💻 {d.get('language') or 'Unknown'}\n"
              f"🗓 Updated: `{d['updated_at'][:10]}`\n\n{(d.get('description') or 'No Description')[:700]}\n\n[Open Repository]({d['html_url']})")
        await event.edit(text,link_preview=False)
    except Exception as e: await event.edit("**֍ GitHub API:** "+str(e)[:180])

@client.Command(command=r"GitUser\s+(.+)")
async def gituser(event):
    await event.edit(client.STRINGS["wait"])
    name=event.pattern_match.group(1).strip().lstrip("@").split("/")[-1]
    try:
        d=await _get(f"{API}/users/{name}")
        if not d:return await event.edit("**֍ User Not Found.**")
        text=(f"**֍ {d['login']}** · {d.get('name') or '—'}\n\n🆔 `{d['id']}` · 👥 Followers: **{d['followers']:,}**\n"
              f"Following: **{d['following']:,}** · Repositories: **{d['public_repos']:,}** · Gists: **{d['public_gists']:,}**\n"
              f"🏢 {d.get('company') or '—'} · 📍 {d.get('location') or '—'}\n\n{(d.get('bio') or 'No Bio')[:500]}\n\n[GitHub Profile]({d['html_url']})")
        if d.get("avatar_url"):
            path=event.client.PATH+f"github-{name}.png"
            async with aiohttp.ClientSession() as s:
                async with s.get(d["avatar_url"]) as r:
                    r.raise_for_status()
                    with open(path,"wb") as f:f.write(await r.read())
            try: await event.client.send_file(event.chat_id,path,caption=text)
            finally:
                if os.path.exists(path):os.remove(path)
            await event.delete()
        else: await event.edit(text)
    except Exception as e: await event.edit("**֍ GitHub API:** "+str(e)[:180])

@client.Command(command=r"GitSearch\s+(.+)")
async def gitsearch(event):
    await event.edit(client.STRINGS["wait"])
    q=event.pattern_match.group(1).strip()
    try:
        d=await _get(f"{API}/search/repositories?q={quote(q)}&sort=stars&order=desc&per_page=8")
        items=d.get("items",[]) if d else []
        if not items:return await event.edit("**֍ No Repositories Found For This Search.**")
        lines=[f"**֍ GitHub · {q}**",""]
        for i,x in enumerate(items,1):
            lines += [f"{i}. [{x['full_name']}]({x['html_url']}) · ⭐ {x['stargazers_count']:,}",(x.get("description") or "No Description")[:150]]
        await event.edit("\n".join(lines),link_preview=False)
    except Exception as e: await event.edit("**֍ Search Failed:** "+str(e)[:160])

# ------------------------------------------------------------------ branch download
PAGE = 8
SESSIONS = {}  # token -> data of an open branch panel


def _clean(text, limit):
    """Make third-party text safe for a Markdown caption and keep it short."""
    text = " ".join(re.sub(r"[*_`~|\[\]]", " ", str(text or "")).split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


async def _optional(url):
    try:
        return await _get(url)
    except Exception:
        return None


def _error(e):
    if getattr(e, "status", None) in (403, 429):
        return "GitHub Rate Limit Reached. Try Again Later."
    return "Repository Download Failed: " + str(e)[:160]


async def _branches(full):
    names = []
    for page in range(1, 4):
        data = await _get(f"{API}/repos/{full}/branches?per_page=100&page={page}")
        names += [x["name"] for x in data or []]
        if len(data or []) < 100:
            return names, False
    return names, True


async def _caption(info, branch, size, count):
    full = info["full_name"]
    langs = await _optional(f"{API}/repos/{full}/languages") or {}
    commit = await _optional(f"{API}/repos/{full}/commits/{quote(branch)}")
    release = await _optional(f"{API}/repos/{full}/releases/latest")
    total = sum(langs.values())
    top = sorted(langs.items(), key=lambda x: x[1], reverse=True)[:4]
    language = " · ".join(f"{n} {v * 100 / total:.1f}%" for n, v in top) if total else "Unknown"
    license_name = (info.get("license") or {}).get("name") or "None"
    state = [n for n, on in (("Fork", info.get("fork")), ("Archived", info.get("archived"))) if on]
    lines = [
        f"📦 `{full}`" + (f" ({', '.join(state)})" if state else ""),
        _clean(info.get("description"), 180) or "No Description",
        "",
        f"**֍ Owner:** `{info['owner']['login']}`",
        f"**֍ Branch:** `{_clean(branch, 60)}` (Default: `{_clean(info['default_branch'], 40)}`, Total: {count})",
        f"⭐ {info['stargazers_count']:,} · 🍴 {info['forks_count']:,} · 👁 {info.get('subscribers_count', 0):,} · 🐛 {info['open_issues_count']:,}",
        f"💻 {language}",
        f"**֍ License:** {_clean(license_name, 50)}",
        f"**֍ Repo Size:** {client.functions.convert_bytes(info.get('size', 0) * 1024)} · ZIP: {client.functions.convert_bytes(size)}",
        f"**֍ Created:** `{info['created_at'][:10]}` · Pushed: `{(info.get('pushed_at') or info['updated_at'])[:10]}`",
    ]
    if info.get("topics"):
        lines.append("🏷 " + _clean(", ".join(info["topics"][:8]), 120))
    if release:
        lines.append(f"**֍ Release:** `{_clean(release.get('tag_name'), 30)}` ({(release.get('published_at') or '')[:10]})")
    if commit:
        data = commit["commit"]
        message = (data.get("message") or "").splitlines()
        lines += ["", f"**֍ Last Commit:** `{commit['sha'][:8]}` ({data['author']['date'][:10]})",
                  f"✍️ {_clean(data['author']['name'], 40)}: {_clean(message[0] if message else '', 90)}"]
    lines += ["", f"[Open On GitHub]({info['html_url']})"]
    return "\n".join(lines)


async def _send_zip(app, status, chat_id, info, branch, count, reply_to=None):
    """Download one branch and send it. Returns an error text, or None on success."""
    full = info["full_name"]
    name = re.sub(r"[^\w.-]+", "-", f"{info['name']}-{branch}")[:80]
    folder = app.PATH + f"git-{secrets.token_hex(4)}/"
    path = folder + name + ".zip"
    try:
        os.makedirs(folder, exist_ok=True)
        url = f"https://codeload.github.com/{full}/zip/refs/heads/{quote(branch)}"
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=900), headers=HEAD) as s:
            async with s.get(url) as r:
                if r.status != 200:
                    return "Branch Not Found Or The Download Is Not Possible."
                size = 0
                with open(path, "wb") as f:
                    async for chunk in r.content.iter_chunked(65536):
                        size += len(chunk)
                        if size > client.MAX_SIZE:
                            return "The Repository Is Larger Than The Upload Limit."
                        f.write(chunk)
        caption = await _caption(info, branch, size, count)
        await app.send_file(chat_id, path, caption=caption, force_document=True, reply_to=reply_to,
                            progress_callback=client.progress(status, upload=True))
    except Exception as e:
        return _error(e)
    finally:
        if os.path.exists(path):
            os.remove(path)
        if os.path.isdir(folder):
            os.rmdir(folder)


def _panel(owner, token, page=0):
    data = SESSIONS[token]
    info, names = data["info"], data["branches"]
    pages = max(1, (len(names) + PAGE - 1) // PAGE)
    page = max(0, min(page, pages - 1))

    def button(label, action, value=0):
        return Button.inline(label, data=f"TP:{owner}:GD:{action}:{token}:{value}")

    rows = []
    for index in range(page * PAGE, min((page + 1) * PAGE, len(names))):
        mark = "⭐ " if names[index] == info["default_branch"] else "🌿 "
        rows.append([button(mark + names[index][:50], "get", index)])
    if pages > 1:
        rows.append([button("«", "page", (page - 1) % pages),
                     Button.inline(f"{page + 1}/{pages}", data="Empty"),
                     button("»", "page", (page + 1) % pages)])
    rows.append([button(client.STRINGS["inline"]["Close"], "close")])
    count = f"{len(names)}+" if data["more"] else len(names)
    text = (f"**֍ GitHub Download**\n\n`{info['full_name']}`\n⭐ {info['stargazers_count']:,} · "
            f"🌿 Branches: {count}\n\n**֍ Select A Branch:**")
    return text, rows


@client.Command(command=r"GitDown\s+(.+)")
async def gitdown(event):
    await event.edit(client.STRINGS["wait"])
    parts = event.pattern_match.group(1).split()
    owner, repo = _repo(parts[0])
    if not owner:
        return await event.edit("**֍ Usage: GitDown Owner/Repository [Branch]**")
    tree = re.search(r"/tree/([^?#]+)", parts[0])
    branch = parts[1] if len(parts) > 1 else (tree.group(1).rstrip("/") if tree else None)
    reply_to = event.reply_message.id if event.is_reply else None
    try:
        info = await _get(f"{API}/repos/{owner}/{repo}")
        if not info:
            return await event.edit("**֍ Repository Not Found Or It Is Private.**")
        names, more = await _branches(info["full_name"])
        if not names:
            return await event.edit("**֍ This Repository Has No Branches.**")
        if branch or len(names) == 1:
            count = f"{len(names)}+" if more else len(names)
            error = await _send_zip(event.client, event, event.chat_id, info, branch or names[0], count, reply_to)
            return await (event.edit(themed(error)) if error else event.delete())
        default = info["default_branch"]
        names.sort(key=lambda n: n != default)
        token = secrets.token_hex(4)
        SESSIONS[token] = {"user": event.client.me.id, "chat": event.chat_id, "reply_to": reply_to,
                           "info": info, "branches": names, "more": more}
        while len(SESSIONS) > 50:
            SESSIONS.pop(next(iter(SESSIONS)))
        result = await event.client.inline_query(client.bot.me.username, f"gitdown:{token}")
        await result[0].click(event.chat_id, reply_to=reply_to)
        await event.delete()
    except Exception as e:
        await event.edit(themed(_error(e)))


@client.Inline(pattern=r"^gitdown:([0-9a-f]+)$")
async def inlinegitdown(event):
    token = event.pattern_match.group(1)
    if SESSIONS.get(token, {}).get("user") != event.sender_id:
        return
    text, rows = _panel(event.sender_id, token)
    await event.answer([event.builder.article("TNTSelf - GitHub", text=text, buttons=rows)], cache_time=0)


@client.Callback(data=r"^TP:(\d+):GD:([a-z]+):([0-9a-f]+):(\d+)$")
async def gitcallback(event):
    owner = int(event.data_match.group(1))
    action = event.data_match.group(2).decode("utf-8")
    token = event.data_match.group(3).decode("utf-8")
    value = int(event.data_match.group(4))
    if action == "close":
        SESSIONS.pop(token, None)
        return await event.edit("**֍ GitHub Panel Closed.**")
    data = SESSIONS.get(token)
    if not data or data["user"] != owner:
        return await event.edit("**֍ This Panel Expired. Send GitDown Again.**")
    if action == "page":
        text, rows = _panel(owner, token, value)
        return await event.edit(text=text, buttons=rows)
    if data.get("busy"):
        return await event.answer("A Download Is Already Running.", show_alert=True)
    data["busy"] = True
    try:
        branch = data["branches"][value]
        await event.answer()
        await event.edit(client.STRINGS["wait"])
        count = f"{len(data['branches'])}+" if data["more"] else len(data["branches"])
        error = await _send_zip(event.user, event, data["chat"], data["info"], branch, count, data["reply_to"])
        text, rows = _panel(owner, token, value // PAGE)
        status = error or f"✅ Sent Branch `{branch}`"
        await event.edit(text=f"{text}\n\n{status}", buttons=rows)
    finally:
        data["busy"] = False
