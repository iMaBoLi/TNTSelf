from TNTSelf import client
import os
import secrets

__NAME__ = "Timer Save"
__INFO__ = {
    "Help": "To Save Every Timer Media (Photo, Video, Gif, Voice, Music, File, ...) In Realm Chat!",
    "Commands": {
        "{CMD}TSave <On-Off>": {
            "Help": "To Turn On-Off Timer Media Save"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Downlaod Timer Medias Has Been {}!**",
    "caption": "**{STR} The Timer Media Was Saved!**\n\n**֍ User:** ( {} )\n**֍ Timer:** ( `{}` )"
}

MEDIA_ATTRS = ("photo", "video", "video_note", "voice", "animation", "audio", "sticker", "document")

def _ttl_seconds(message):
    raw_media = getattr(getattr(message, "raw", None), "media", None)
    ttl = getattr(raw_media, "ttl_seconds", None)
    if ttl:
        return ttl
    for attr in MEDIA_ATTRS:
        ttl = getattr(getattr(message, attr, None), "ttl_seconds", None)
        if ttl:
            return ttl
    return None

@client.Command(command="TSave (On|Off)")
async def tsave(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("TIMER_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))

@client.Command(onlysudo=False)
async def timermedias(event):
    if not event.is_private or event.is_sudo or event.is_bot: return
    if not event.media: return
    tmode = event.client.DB.get_key("TIMER_MODE") or "OFF"
    if tmode != "ON": return
    ttl_seconds = _ttl_seconds(event)
    if not ttl_seconds: return
    sender = event.from_user
    mention = client.functions.mention(sender)
    ttl = client.functions.convert_time(ttl_seconds)
    caption = client.getstrings(STRINGS)["caption"].format(mention, ttl)
    file = None
    try:
        file = await event.download_media(client.PATH + f"TSave-{secrets.token_hex(4)}")
        if not file or not os.path.exists(file):
            return
        await event.client.send_file(event.client.REALM, file, caption=caption)
    finally:
        if file and os.path.exists(file):
            try:
                os.remove(file)
            except OSError:
                pass
