from TNTSelf import client
import requests
import os

__INFO__ = {
    "Category": "Practical",
    "Name": "GitHub Repo Info",
    "Info": {
        "Help": "Fetch information about GitHub repositories and download them as ZIP files!",
        "Commands": {
            "{CMD}RepoInfo <username/repo>": {
                "Help": "Fetch repository information"
            },
            "{CMD}DownloadRepo <username/repo>": {
                "Help": "Download repository as ZIP file"
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "repo_info": "**Repository Information**\n\n**Name:** {name}\n**Description:** {description}\n**Stars:** {stars}\n**Forks:** {forks}\n**Open Issues:** {issues}",
    "downloaded": "The repository `{}` has been downloaded and sent as a ZIP file."
}

@client.Command(command="RepoInfo (.*)")
async def repo_info(event):
    await event.edit(client.STRINGS["wait"])
    repo = event.pattern_match.group(1)
    url = f"https://api.github.com/repos/{repo}"
    response = requests.get(url).json()
    if response.get("message") == "Not Found":
        await event.edit(f"Repository `{repo}` not found.")
        return
    
    info = STRINGS["repo_info"].format(
        name=response["full_name"],
        description=response["description"],
        stars=response["stargazers_count"],
        forks=response["forks_count"],
        issues=response["open_issues_count"]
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
    
    zip_path = f"{repo.split("/")[-1]}.zip"
    with open(zip_path, "wb") as f:
        f.write(zip_response.content)
    
    await event.client.send_file(event.chat_id, zip_path)
    os.remove(zip_path)
    await event.edit(STRINGS["downloaded"].format(repo))