from TNTSelf import client
import os

__NAME__ = "Rubika"
__INFO__ = {
    "Help": "To Setting Bot For Your Rubika Account!",
    "Commands": {
        "{CMD}SetRubika": {
            "Help": "To Set Rubika Session File",
            "Input": ["File"],
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "setrubika": "**{STR} The Rubika Session Has Been Saved!**\n\n**{STR} My Guid:** ( `{}` )\n**{STR} Name:** ( `{}` )\n**{STR} Phone Number:** ( `{}` )",
    "invses": "**{STR} The Rubika Session Is Expired Or Invalid!**",
 }

@client.Command(command="SetRubika")
async def setrubikasession(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply(["File"]):
        return await event.edit(reply)
    info = await event.reply_message.save()
    info["file_name"] = event.client.PATH + "RubikaSession.rp"
    event.client.DB.set_key("RUBIKA_SESSION", info)
    await event.reply_message.download_media(info["file_name"])
    rubika = await client.create_rubika(event.client)
    if not rubika:
        return await event.edit(client.getstrings(STRINGS)["invses"])
    setattr(event.client, "RUBIKA", rubika)
    await rubika.start()
    rinfo = await rubika.get_me()
    text = client.getstrings(STRINGS)["setrubika"].format(rinfo["user"]["user_guid"], rinfo["user"]["first_name"], ("+" + rinfo["user"]["phone"]))
    await event.edit(text)