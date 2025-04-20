from TNTSelf import client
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
    "notsearch": "**{STR} The SoundCloud Search For Query** ( `{}` ) **Is Not Founded!**",
    "searchinfo": "**{STR} Title:** ( `{}` )\n\n**{STR} Track ID:** ( `{}` )\n**{STR} Genre:** ( `{}` )\n**{STR} Label:** ( `{}` )\n**{STR} Likes:** ( `{}` )\n**{STR} Duration:** ( `{}` )\n**{STR} Uploader:** ( `{}` - `{}` )\n\n**[{STR} Get Track Info]({})**\n**[{STR} Get User Info]({})**",
    "searchresults": "**{STR} The SoundCloud Tracks For Query** ( `{}` ) **Is Sended!**",
    "notrepo": "**{STR} The Github Repository Is Not Founded!**\n\n**{STR} UserName:** ( `{}` )\n**{STR} Repository Name:** ( `{}` )",
    "repoinfo": "**{STR} Name:** ( `{}` )\n\n**{STR} Watchs:** ( `{}` )\n**{STR} Stars:** ( `{}` )\n**{STR} Forks:** ( `{}` )\n**{STR} Issues:** ( `{}` )\n**{STR} Uploader:** ( `{}` - `{}` )\n**{STR} Size:** ( `{}` )\n**{STR} Link:** ( {} )\n\n**{STR} Description:** ( `{}` )",
    "notuser": "**{STR} The SoundCloud User** ( `{}` ) **Is Not Founded!**",
    "userinfo": "**{STR} Full Name:** ( `{}` )\n\n**{STR} User ID:** ( `{}` )\n**{STR} Tracks:** ( `{}` )\n**{STR} PlayLists:** ( `{}` )\n**{STR} Followers:** ( `{}` )\n**{STR} Likes:** ( `{}` )\n**{STR} Link:** ( {} )\n\n**{STR} Description:** ( `{}` )",
}

@client.Command(command=r"GitRepo (?:https?://)?github\.com/([^/]+)/([^/#?]+)")
async def getrepoinfo(event):
    await event.edit(client.STRINGS["wait"])
    username = event.pattern_match.group(1)
    reponame = event.pattern_match.group(2)
    url = f"https://api.github.com/repos/{username}/{reponame}"
    response = requests.get(url).json()
    if response.get("status") == "404":
        return await event.edit(client.getstrings(STRINGS)["notrepo"].format(username, reponame))
    info = client.getstrings(STRINGS)["repoinfo"].format(
        response["name"],
        response["watchers_count"],
        response["stargazers_count"],
        response["forks_count"],
        response["open_issues_count"],
        response["owner"]["login"],
        response["owner"]["id"],
        client.functions.convert_bytes(response["size"] * 1000),
        response["html_url"],
        response["description"],
    )
    await event.edit(info)

@client.Command(command="DownloadRepo (.*)")
async def download_repo(event):
    await event.edit(client.STRINGS["wait"])
    repo = event.pattern_match.group(1)
    url = f"https://api.github.com/repos/{repo}"
    response = requests.get(url).json()
    if response.get("message") == "Not Found":
        await event.edit(f"Repository `{repo}` not found.")
        return
    
    default_branch = response.get("default_branch", "master")
    
    # Download the repository as ZIP
    zip_url = f"https://github.com/{repo}/archive/refs/heads/{default_branch}.zip"
    zip_response = requests.get(zip_url)
    
    if zip_response.status_code == 404:
        await event.edit(f"Failed to download repository `{repo}`.")
        return
    
    #zip_path = f"{repo.split("/")[-1]}.zip"
    with open(zip_path, "wb") as f:
        f.write(zip_response.content)
    
    await event.client.send_file(event.chat_id, zip_path)
    os.remove(zip_path)
    await event.edit(STRINGS["downloaded"].format(repo))