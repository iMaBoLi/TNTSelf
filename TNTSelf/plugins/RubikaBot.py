from TNTSelf import client
import asyncio

__NAME__ = "Rubika"
__INFO__ = {
    "Help": "To Setting Bot For Your Rubika Account!",
    "Commands": {
        "{CMD}SetRubika <Auth>:<Private>": {
            "Help": "To Set Rubika Session Information",
            "Input": {
                "<Auth>": "Auth Key Of Rubika",
                "<Private>": "Private Key Of Rubika"
            },
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "setrubika": "**{STR} The Rubika Session Has Been Saved!**\n\n**{STR} My Guid:** ( `{}` )\n**{STR} Name:** ( `{}` )\n**{STR} Phone Number:** ( `{}` )",
    "invses": "**{STR} The Rubika Session Is Expired Or Invalid!**",
 }

@client.Command(command="SetRubika (.*)\:(.*)")
async def setrubikasession(event):
    await event.edit(client.STRINGS["wait"])
    auth = str(event.pattern_match.group(1))
    private = str(event.pattern_match.group(2))
    info = {"auth_key": auth, "private_key": private}
    event.client.DB.set_key("RUBIKA_SESSION", info)
    rubika = await client.create_rubika(event.client)
    if not rubika:
        return await event.edit(client.getstrings(STRINGS)["invses"])
    setattr(event.client, "RUBIKA", rubika)
    tasks = list()
    tasks.append(rubika.run())
    await asyncio.gather(*tasks)
    rinfo = await rubika.get_me()
    text = client.getstrings(STRINGS)["setrubika"].format(rinfo["user"]["user_guid"], rinfo["user"]["first_name"], ("+" + rinfo["user"]["phone"]))
    await event.edit(text)