import os, re
from urllib.parse import quote
import aiohttp
from TNTSelf import client

__NAME__="Github"
__INFO__={"Help":"Search GitHub repositories, inspect repositories/users and download source archives.","Commands":{"{CMD}GitSearch <Query>":{"Help":"Search repositories."},"{CMD}GitRepo <Owner/Repo>":{"Help":"Show repository details."},"{CMD}GitUser <Username>":{"Help":"Show GitHub user profile."},"{CMD}GitDown <Owner/Repo> [Branch]":{"Help":"Download repository ZIP archive."}}}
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
    if not owner:return await event.edit("Usage: GitRepo owner/repository")
    try:
        d=await _get(f"{API}/repos/{owner}/{repo}")
        if not d:return await event.edit("Repository not found or it is private.")
        text=(f"📦 **{d['full_name']}**\n\n⭐ Stars: **{d['stargazers_count']:,}** · 🍴 Forks: **{d['forks_count']:,}**\n"
              f"👁 Watchers: **{d['watchers_count']:,}** · 🐛 Issues: **{d['open_issues_count']:,}**\n"
              f"🌿 Branch: `{d['default_branch']}` · 💻 {d.get('language') or 'Unknown'}\n"
              f"🗓 Updated: `{d['updated_at'][:10]}`\n\n{(d.get('description') or 'No description')[:700]}\n\n[Open repository]({d['html_url']})")
        await event.edit(text,link_preview=False)
    except Exception as e: await event.edit("GitHub API: "+str(e)[:180])

@client.Command(command=r"GitUser\s+(.+)")
async def gituser(event):
    await event.edit(client.STRINGS["wait"])
    name=event.pattern_match.group(1).strip().lstrip("@").split("/")[-1]
    try:
        d=await _get(f"{API}/users/{name}")
        if not d:return await event.edit("User not found.")
        text=(f"👤 **{d['login']}** · {d.get('name') or '—'}\n\n🆔 `{d['id']}` · 👥 Followers: **{d['followers']:,}**\n"
              f"Following: **{d['following']:,}** · Repositories: **{d['public_repos']:,}** · Gists: **{d['public_gists']:,}**\n"
              f"🏢 {d.get('company') or '—'} · 📍 {d.get('location') or '—'}\n\n{(d.get('bio') or 'No bio')[:500]}\n\n[GitHub profile]({d['html_url']})")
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
    except Exception as e: await event.edit("GitHub API: "+str(e)[:180])

@client.Command(command=r"GitSearch\s+(.+)")
async def gitsearch(event):
    await event.edit(client.STRINGS["wait"])
    q=event.pattern_match.group(1).strip()
    try:
        d=await _get(f"{API}/search/repositories?q={quote(q)}&sort=stars&order=desc&per_page=8")
        items=d.get("items",[]) if d else []
        if not items:return await event.edit("No repositories found for this search.")
        lines=[f"🔎 **GitHub · {q}**",""]
        for i,x in enumerate(items,1):
            lines += [f"{i}. [{x['full_name']}]({x['html_url']}) · ⭐ {x['stargazers_count']:,}",(x.get("description") or "No description")[:150]]
        await event.edit("\n".join(lines),link_preview=False)
    except Exception as e: await event.edit("Search failed: "+str(e)[:160])

@client.Command(command=r"GitDown\s+(.+)")
async def gitdown(event):
    await event.edit(client.STRINGS["wait"])
    parts=event.pattern_match.group(1).split()
    owner,repo=_repo(parts[0])
    if not owner:return await event.edit("Usage: GitDown owner/repository [branch]")
    path=event.client.PATH+f"{owner}-{repo}.zip"
    try:
        d=await _get(f"{API}/repos/{owner}/{repo}")
        if not d:return await event.edit("Repository not found.")
        branch=parts[1] if len(parts)>1 else d["default_branch"]
        url=f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/{branch}"
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=120)) as s:
            async with s.get(url) as r:
                if r.status!=200: return await event.edit("Branch not found or the download is not possible.")
                size=0
                with open(path,"wb") as f:
                    async for chunk in r.content.iter_chunked(65536):
                        size+=len(chunk)
                        if size>client.MAX_SIZE:
                            f.close();os.remove(path)
                            return await event.edit("The repository is larger than the upload limit.")
                        f.write(chunk)
        await event.client.send_file(event.chat_id,path,caption=f"📦 **{d['full_name']} · {branch}**\n⭐ {d['stargazers_count']:,}")
        await event.delete()
    except Exception as e: await event.edit("Repository download failed: "+str(e)[:160])
    finally:
        if os.path.exists(path):os.remove(path)
