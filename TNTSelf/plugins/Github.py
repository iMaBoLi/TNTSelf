from TNTSelf import client
from telethon import functions, types
import requests
import os

__INFO__ = {
    "Category": "Usage",
    "Name": "Github",
    "Info": {
        "Help": "To Search And Download GitHub Repositories!",
        "Commands": {
            "{CMD}GitSearch <query>": {
                "Help": "Seach Repositories",
                "Input": {
                    "<query>": "Query For Search",
                },
            },
            "{CMD}GitRepo <link>": {
                "Help": "Get Repository Info",
                "Input": {
                    "<link>": "Link Of Repository",
                },
            },
            "{CMD}GitUser <username>": {
                "Help": "Get User Info",
                "Input": {
                    "<username>": "Username Of User",
                },
            },
            "{CMD}GitDown <link>": {
                "Help": "Download Repositories",
                "Input": {
                    "<link>": "Link Of Repository",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "notrepo": "**{STR} The Github Repository Is Not Founded!**\n\n**{STR} UserName:** ( `{}` )\n**{STR} Repository Name:** ( `{}` )",
    "repoinfo": "**{STR} Name:** ( `{}` )\n\n**{STR} Watchs:** ( `{}` )\n**{STR} Stars:** ( `{}` )\n**{STR} Forks:** ( `{}` )\n**{STR} Issues:** ( `{}` )\n**{STR} Default Branch:** ( `{}` )\n**{STR} Uploader:** ( `{}` - `{}` )\n\n**{STR} Description:** ( `{}` )\n\n**[{STR} Download Repository]({})**",
    "notdown": "**{STR} The Github Repository Is Not Downloaded!**\n\n**{STR} UserName:** ( `{}` )\n**{STR} Repository Name:** ( `{}` )\n**{STR} Branch:** ( `{}` )",
    "drepoinfo": "**{STR} Name:** ( `{}` )\n\n**{STR} Watchs:** ( `{}` )\n**{STR} Stars:** ( `{}` )\n**{STR} Forks:** ( `{}` )\n**{STR} Issues:** ( `{}` )\n**{STR} Default Branch:** ( `{}` )\n**{STR} Uploader:** ( `{}` - `{}` )\n\n**{STR} Description:** ( `{}` )",
    "notuser": "**{STR} The Github User** ( `{}` ) **Is Not Founded!**",
    "userinfo": "**{STR} Name:** ( `{}` )\n\n**{STR} ID:** ( `{}` )\n**{STR} Followers:** ( `{}` )\n**{STR} Followings:** ( `{}` )\n**{STR} Repos:** ( `{}` )\n**{STR} Gists:** ( `{}` )\n\n**{STR} Bio:** ( `{}` )",
    "notsearchrepo": "**{STR} The Github Search For Query** ( `{}` ) **Is Not Founded!**",
}

@client.Command(command=r"GitRepo (?:https?://)?github\.com/([^/]+)/([^/#?]+)")
async def getrepoinfo(event):
    await event.edit(client.STRINGS["wait"])
    username = event.pattern_match.group(1)
    reponame = event.pattern_match.group(2)
    repourl = f"https://api.github.com/repos/{username}/{reponame}"
    repoinfo = requests.get(repourl)
    repoinfo = repoinfo.json()
    if repoinfo.get("status") == "404":
        return await event.edit(client.getstrings(STRINGS)["notrepo"].format(username, reponame))
    text = client.getstrings(STRINGS)["repoinfo"].format(
        repoinfo["name"],
        repoinfo["watchers_count"],
        repoinfo["stargazers_count"],
        repoinfo["forks_count"],
        repoinfo["open_issues_count"],
        repoinfo["default_branch"],
        repoinfo["owner"]["login"],
        repoinfo["owner"]["id"],
        repoinfo["description"],
        f"http://t.me/share/text?text={client.CMD}GitDown+{repoinfo['html_url']}",
    )
    await event.edit(text)
    
@client.Command(command=r"GitDown (?:https?://)?github\.com/([a-zA-Z0-9\-\_]+)/([a-zA-Z0-9\-\_]+) ?(.*)?")
async def downrepo(event):
    await event.edit(client.STRINGS["wait"])
    username = event.pattern_match.group(1)
    reponame = event.pattern_match.group(2)
    branch = event.pattern_match.group(3)
    repourl = f"https://api.github.com/repos/{username}/{reponame}"
    repoinfo = requests.get(repourl)
    repoinfo = repoinfo.json()
    if repoinfo.get("status") == "404":
        return await event.edit(client.getstrings(STRINGS)["notrepo"].format(username, reponame))
    caption = client.getstrings(STRINGS)["drepoinfo"].format(
        repoinfo["name"],
        repoinfo["watchers_count"],
        repoinfo["stargazers_count"],
        repoinfo["forks_count"],
        repoinfo["open_issues_count"],
        repoinfo["default_branch"],
        repoinfo["owner"]["login"],
        repoinfo["owner"]["id"],
        repoinfo["description"],
    )
    defbranch = repoinfo["default_branch"] if not branch else branch
    zipurl = f"https://github.com/{username}/{reponame}/archive/refs/heads/{defbranch}.zip"
    zippath = event.client.PATH + f'{repoinfo["name"]}-{defbranch}.zip'
    try:
        await client.functions.download_file(zipurl, zippath)
    except:
        return await event.edit(client.getstrings(STRINGS)["notdown"].format(username, reponame, defbranch))
    await event.client.send_file(event.chat_id, zippath, caption=caption)
    os.remove(zippath)
    await event.delete()
    
@client.Command(command=r"GitUser (?:https?://)?github\.com/([^/]+)")
async def getuserinfo(event):
    await event.edit(client.STRINGS["wait"])
    username = event.pattern_match.group(1)
    userurl = f"https://api.github.com/users/{username}"
    userinfo = requests.get(userurl)
    userinfo = userinfo.json()
    if userinfo.get("status") == "404":
        return await event.edit(client.getstrings(STRINGS)["notuser"].format(username))
    caption = client.getstrings(STRINGS)["userinfo"].format(
        userinfo["name"],
        userinfo["id"],
        userinfo["followers"],
        userinfo["following"],
        userinfo["public_repos"],
        userinfo["public_gists"],
        userinfo["bio"],
    )
    avurl = userinfo["avatar_url"]
    avpath = event.client.PATH + f'GIT-{userinfo["login"]}.jpg'
    await client.functions.download_file(avurl, avpath)
    await event.client.send_file(event.chat_id, avpath, caption=caption)
    os.remove(avpath)
    await event.delete()
    
@client.Command(command="GitSearch (.*)")
async def gitsearch(event):
    await event.edit(client.STRINGS["wait"])
    query = event.pattern_match.group(1)
    message = "@" + client.bot.me.username + " " + "Github:" + query
    await event.client(functions.messages.SaveDraftRequest(peer=event.chat_id, message=message))
    await event.delete()

@client.Inline(pattern=r"Github\:(.*)")
async def githubsearchinline(event):
    query = event.pattern_match.group(1)
    answers = []
    searchurl = f"https://api.github.com/search/repositories?q={query}"
    searchs = requests.get(searchurl)
    searchs = searchs.json()
    if searchs.get("total_count") == 0:
        text = client.getstrings(STRINGS)["notsearchrepo"].format(query)
        answer = event.builder.article(
            title="• GitHub Search Error •",
            text=text,
        )
        answers.append(answer)
    else:
        for repoinfo in searchs["items"][:20]:
            text = client.getstrings(STRINGS)["repoinfo"].format(
                repoinfo["name"],
                repoinfo["watchers_count"],
                repoinfo["stargazers_count"],
                repoinfo["forks_count"],
                repoinfo["open_issues_count"],
                repoinfo["default_branch"],
                repoinfo["owner"]["login"],
                repoinfo["owner"]["id"],
                repoinfo["description"],
                f"http://t.me/share/text?text={client.CMD}GitDown+{repoinfo['html_url']}",
            )
            answer = event.builder.article(
                title=repoinfo["name"],
                description=repoinfo["owner"]["login"],
                text=text,
            )
            answers.append(answer)
    await event.answer(answers)