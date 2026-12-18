from pyrogram import enums
from TNTSelf import client

__NAME__ = "Filter Media Pv"
__INFO__ = {
    "Help": "To Delete Private Messages By Type ( Text, Media, Photo, Video, Gif, Voice, Music, Sticker, File, Link ) And Block The Sender!",
    "Commands": {
        "{CMD}Panel": {
            "Help": "To Turn On-Off Each Pv Filter Type",
            "Note": "Open the Panel, go to the Filters page and switch the types you want. Messages of an enabled type from non-white, non-sudo users are deleted and the sender is blocked."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

@client.Command(onlysudo=False, allowedits=False)
async def mediafilterpv(event):
    if not event.is_private or event.is_white or event.is_sudo or event.is_bot: return
    mtype = event.mediatype()
    MODES = {}
    for Mode in client.functions.PVFILTERS:
        getmode = event.client.DB.get_key(Mode) or "OFF" 
        MODES.update({Mode: getmode})
    if event.text and MODES["FILTERPV_TEXT"] == "ON":
        event.checkSpam(bantime=0, block=True)
        await event.delete()
    elif event.media and MODES["FILTERPV_MEDIA"] == "ON":
        event.checkSpam(bantime=0, block=True)
        await event.delete()
    elif mtype and mtype.endswith("Photo") and MODES["FILTERPV_PHOTO"] == "ON":
        event.checkSpam(bantime=0, block=True)
        await event.delete()
    elif mtype and mtype == "Video" and MODES["FILTERPV_VIDEO"] == "ON":
        event.checkSpam(bantime=0, block=True)
        await event.delete()
    elif mtype and mtype == "Gif" and MODES["FILTERPV_GIF"] == "ON":
        event.checkSpam(bantime=0, block=True)
        await event.delete()
    elif mtype and mtype == "Voice" and MODES["FILTERPV_VOICE"] == "ON":
        event.checkSpam(bantime=0, block=True)
        await event.delete()
    elif mtype and mtype == "Music" and MODES["FILTERPV_MUSIC"] == "ON":
        event.checkSpam(bantime=0, block=True)
        await event.delete()
    elif mtype and mtype in ["Sticker", "ASticker", "VSticker"] and MODES["FILTERPV_STICKER"] == "ON":
        event.checkSpam(bantime=0, block=True)
        await event.delete()
    elif mtype and mtype.endswith("File") and MODES["FILTERPV_FILE"] == "ON":
        event.checkSpam(bantime=0, block=True)
        await event.delete()
    elif event.text and MODES["FILTERPV_LINK"] == "ON":
        urls = (enums.MessageEntityType.URL, enums.MessageEntityType.TEXT_LINK)
        if any(entity.type in urls for entity in (event.entities or [])):
            event.checkSpam(bantime=0, block=True)
            await event.delete()