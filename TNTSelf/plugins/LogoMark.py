import asyncio
import json
import os
import secrets
import shlex

from PIL import Image

from TNTSelf import client
from TNTSelf import tl as types
from TNTSelf.compat import Button

__NAME__ = "Logo"
__INFO__ = {
    "Help": "Save A Logo / Watermark And Stamp It On Photos And Videos (Size, Position, Opacity).",
    "Commands": {
        "{CMD}SetLogo": {"Help": "Save The Replied Photo As Your Logo.", "Reply": ["Photo"]},
        "{CMD}GetLogo": {"Help": "Get The Saved Logo."},
        "{CMD}DelLogo": {"Help": "Delete The Saved Logo."},
        "{CMD}AddLogo": {"Help": "Add The Logo To A Photo / Video (Pick Size & Position With Buttons).", "Reply": ["Photo", "Video"]},
        "{CMD}QLogo <Size 1-5> <Position 1-9>": {
            "Help": "Quick Add Without Panel. Size: 1 Very Small … 5 Very Big. Position: Grid 1-9 (1 Top-left, 5 Center, 9 Bottom-right).",
            "Reply": ["Photo", "Video"]},
        "{CMD}LogoOpacity <10-100>": {"Help": "Logo Opacity In Percent (Default 100)."},
        "{CMD}LogoMargin <0-200>": {"Help": "Distance From The Edge In Pixels (Default 20)."},
        "{CMD}LogoInfo": {"Help": "Show Logo Settings."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "save": "**{STR} The Logo Image Has Been Saved!**",
    "notsave": "**{STR} The Logo Image Is Not Saved!**",
    "getlogo": "**{STR} The Logo Image!**",
    "dellogo": "**{STR} The Logo Has Been Deleted!**",
    "sizelogo": "**{STR} Select Size Of Logo For Adding To {}:**",
    "wherelogo": "**{STR} Select Location Of Logo For Adding To {}:**",
    "adding": "**{STR} The Logo Is Adding To Your {}!**\n\n`{STR} Please Wait ...`",
    "added": "**{STR} The Logo Is Added To Your {} Successfully!**",
    "failed": "**{STR} Adding The Logo Failed:** `{}`",
    "opacity": "**{STR} Logo Opacity:** `{}%`",
    "margin": "**{STR} Logo Margin:** `{}px`",
}

SIZES = {"verysmall": 6, "small": 5, "medium": 4, "big": 3, "verybig": 2}
SIZE_BY_NUM = {1: "verysmall", 2: "small", 3: "medium", 4: "big", 5: "verybig"}
GRID = ["↖️", "⬆️", "↗️", "⬅️", "⏺", "➡️", "↙️", "⬇️", "↘️"]


def logo_path(account):
    return account.PATH + "LOGO.png"


def position(where, width, height, lw, lh, margin):
    col, row = GRID.index(where) % 3, GRID.index(where) // 3
    x = (margin, (width - lw) // 2, width - lw - margin)[col]
    y = (margin, (height - lh) // 2, height - lh - margin)[row]
    return max(0, round(x)), max(0, round(y))


async def ensure_logo(account):
    path = logo_path(account)
    if os.path.exists(path):
        return path
    info = account.DB.get_key("LOGO_FILE") or {}
    if not info:
        return None
    try:
        get = await account.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
        await get.download_media(path)
    except Exception:
        return None
    return path if os.path.exists(path) else None


def _logo_size(width, height, numsize, logo):
    minsize = min(width, height)
    target = round(minsize / numsize)
    lw, lh = logo.size
    scale = target / max(lw, lh)
    return max(1, round(lw * scale)), max(1, round(lh * scale))


def stamp_photo(src, logo, output, size, where, opacity, margin):
    image = Image.open(src).convert("RGBA")
    lg = Image.open(logo).convert("RGBA")
    lg = lg.resize(_logo_size(*image.size, SIZES[size], lg))
    if opacity < 100:
        alpha = lg.getchannel("A").point(lambda p: p * opacity // 100)
        lg.putalpha(alpha)
    image.alpha_composite(lg, position(where, image.width, image.height, lg.width, lg.height, margin))
    image.save(output, "PNG")


async def stamp_video(src, logo, output, size, where, opacity, margin):
    cmd = f"ffprobe -v error -select_streams v:0 -show_entries stream=width,height:format=duration -of json {shlex.quote(src)}"
    out, err = await client.functions.runcmd(cmd)
    info = json.loads(out)
    width, height = int(info["streams"][0]["width"]), int(info["streams"][0]["height"])
    duration = float(info.get("format", {}).get("duration") or 0)
    lg = await asyncio.to_thread(Image.open, logo)
    lw, lh = _logo_size(width, height, SIZES[size], lg)
    x, y = position(where, width, height, lw, lh, margin)
    chain = f"[1:v]scale={lw}:{lh},format=rgba"
    if opacity < 100:
        chain += f",colorchannelmixer=aa={opacity / 100:.2f}"
    flt = f"{chain}[logo];[0:v][logo]overlay={x}:{y}"
    cmd = (f"ffmpeg -y -i {shlex.quote(src)} -i {shlex.quote(logo)} -filter_complex {shlex.quote(flt)} "
           f"-c:a copy -movflags +faststart {shlex.quote(output)}")
    out, err = await client.functions.runcmd(cmd)
    if not os.path.exists(output):
        raise RuntimeError((err or "ffmpeg Failed")[-150:])
    return width, height, round(duration)


def _opts(account):
    db = account.DB
    return int(db.get_key("LOGO_OPACITY") or 100), int(db.get_key("LOGO_MARGIN") if db.get_key("LOGO_MARGIN") is not None else 20)


async def _finish(account, chatid, downfile, cover, mtype, size, where, status=None, reply_to=None):
    logo = await ensure_logo(account)
    if not logo:
        raise RuntimeError("Logo Is Not Saved")
    opacity, margin = _opts(account)
    output = account.PATH + "AddedLogo-" + os.path.splitext(os.path.basename(downfile))[0] + (".png" if "Photo" in mtype else ".mp4")
    attributes, force_document = [], True
    try:
        if "Photo" in mtype:
            await asyncio.to_thread(stamp_photo, downfile, logo, output, size, where, opacity, margin)
        else:
            w, h, d = await stamp_video(downfile, logo, output, size, where, opacity, margin)
            attributes = [types.DocumentAttributeVideo(duration=d, w=w, h=h, supports_streaming=True)]
            force_document = False
        caption = client.getstrings(STRINGS)["added"].format(mtype)
        kw = {"progress_callback": client.progress(event=status, upload=True)} if status is not None else {}
        await account.send_file(chatid, output, thumb=cover, attributes=attributes, force_document=force_document, caption=caption, **kw)
    finally:
        for path in (downfile, output, cover):
            if path and os.path.exists(path):
                os.remove(path)


async def _download(event):
    token = secrets.token_hex(nbytes=5)
    callback = event.progress(download=True)
    downfile = await event.reply_message.download_media(event.client.PATH + f"LOGOFILE-{token}", progress_callback=callback)
    cover = None
    media = event.reply_message.video or event.reply_message.document
    thumbs = getattr(media, "thumbs", None)
    if thumbs:
        try:
            cover = await event.client.download_media(thumbs[0].file_id, event.client.PATH + token + ".jpg")
        except Exception:
            cover = None
    return token, downfile, cover


@client.Command(command="SetLogo")
async def setlogo(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    event.client.DB.set_key("LOGO_FILE", await event.reply_message.save())
    path = logo_path(event.client)
    if os.path.exists(path):
        os.remove(path)
    await event.client.download_media(event.reply_message, path)
    await event.edit(client.getstrings(STRINGS)["save"])


@client.Command(command="GetLogo")
async def getlogo(event):
    await event.edit(client.STRINGS["wait"])
    path = await ensure_logo(event.client)
    if not path:
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    await event.client.send_file(event.chat_id, path, force_document=True, caption=client.getstrings(STRINGS)["getlogo"])
    await event.delete()


@client.Command(command="DelLogo")
async def dellogo(event):
    path = logo_path(event.client)
    if os.path.exists(path):
        os.remove(path)
    event.client.DB.del_key("LOGO_FILE")
    await event.edit(client.getstrings(STRINGS)["dellogo"])


@client.Command(command=r"LogoOpacity (\d+)")
async def logoopacity(event):
    value = max(10, min(100, int(event.pattern_match.group(1))))
    event.client.DB.set_key("LOGO_OPACITY", value)
    await event.edit(client.getstrings(STRINGS)["opacity"].format(value))


@client.Command(command=r"LogoMargin (\d+)")
async def logomargin(event):
    value = max(0, min(200, int(event.pattern_match.group(1))))
    event.client.DB.set_key("LOGO_MARGIN", value)
    await event.edit(client.getstrings(STRINGS)["margin"].format(value))


@client.Command(command="LogoInfo")
async def logoinfo(event):
    opacity, margin = _opts(event.client)
    saved = "✅" if event.client.DB.get_key("LOGO_FILE") else "❌"
    await event.edit(f"**֍ Logo**\n\n**֍ Saved:** {saved}\n**֍ Opacity:** `{opacity}%`\n**֍ Margin:** `{margin}px`")


async def _check_inputs(event):
    if reply := event.checkReply(["Photo", "Video"]):
        await event.edit(reply)
        return False
    if event.reply_message.file.size > client.MAX_SIZE:
        await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
        return False
    if not await ensure_logo(event.client):
        await event.edit(client.getstrings(STRINGS)["notsave"])
        return False
    return True


@client.Command(command=r"QLogo ([1-5]) ([1-9])")
async def qlogo(event):
    await event.edit(client.STRINGS["wait"])
    if not await _check_inputs(event):
        return
    size = SIZE_BY_NUM[int(event.pattern_match.group(1))]
    where = GRID[int(event.pattern_match.group(2)) - 1]
    mtype = event.reply_message.mediatype()
    token, downfile, cover = await _download(event)
    await event.edit(client.getstrings(STRINGS)["adding"].format(mtype))
    try:
        await _finish(event.client, event.chat_id, downfile, cover, mtype, size, where, event)
        await event.delete()
    except Exception as exc:
        await event.edit(client.getstrings(STRINGS)["failed"].format(str(exc).replace("`", "'")[:150]))


@client.Command(command="AddLogo")
async def addlogo(event):
    await event.edit(client.STRINGS["wait"])
    if not await _check_inputs(event):
        return
    token, downfile, cover = await _download(event)
    addlogos = event.client.DB.get_key("ADDING_LOGOS") or {}
    addlogos[token] = {"file": downfile, "cover": cover, "chatid": event.chat_id, "type": event.reply_message.mediatype(), "size": None}
    event.client.DB.set_key("ADDING_LOGOS", addlogos)
    res = await event.client.inline_query(client.bot.me.username, f"AddLogo:{token}")
    await res[0].click(event.chat_id, reply_to=event.reply_message.id)
    await event.delete()


@client.Inline(pattern=r"AddLogo\:(.*)")
async def addlogo_inline(event):
    token = event.pattern_match.group(1)
    addlogos = event.user.DB.get_key("ADDING_LOGOS") or {}
    text = client.getstrings(STRINGS)["sizelogo"].format(addlogos[token]["type"])
    buttons = []
    for size in ["Very Small", "Small", "Medium", "Big", "Very Big"]:
        ssize = size.replace(" ", "").lower()
        buttons.append(Button.inline(f"• {size} •", data=f"WAddLogo:{token}:{ssize}"))
    buttons = client.functions.chunker(buttons, [2, 1, 2])
    await event.answer([event.builder.article("TNTSelf - Add Logo", text=text, buttons=buttons)])


@client.Callback(data=r"WAddLogo\:(.*)\:(.*)")
async def waddlogo(event):
    token = event.data_match.group(1).decode("utf-8")
    size = event.data_match.group(2).decode("utf-8")
    addlogos = event.user.DB.get_key("ADDING_LOGOS") or {}
    if token not in addlogos or size not in SIZES:
        return await event.answer("This Request Has Expired.", alert=True)
    addlogos[token]["size"] = size
    event.user.DB.set_key("ADDING_LOGOS", addlogos)
    text = client.getstrings(STRINGS)["wherelogo"].format(addlogos[token]["type"])
    buttons = [Button.inline(where, data=f"FAddLogo:{token}:{where}") for where in GRID]
    await event.edit(text=text, buttons=list(client.functions.chunks(buttons, 3)))


@client.Callback(data=r"FAddLogo\:(.*)\:(.*)")
async def faddlogo(event):
    token = event.data_match.group(1).decode("utf-8")
    where = event.data_match.group(2).decode("utf-8")
    addlogos = event.user.DB.get_key("ADDING_LOGOS") or {}
    info = addlogos.pop(token, None)
    if not info or where not in GRID or not info.get("size"):
        return await event.answer("This Request Has Expired.", alert=True)
    event.user.DB.set_key("ADDING_LOGOS", addlogos)
    await event.edit(client.getstrings(STRINGS)["adding"].format(info["type"]))
    try:
        await _finish(event.user, info["chatid"], info["file"], info["cover"], info["type"], info["size"], where, event)
        await event.edit(client.getstrings(STRINGS)["added"].format(info["type"]))
    except Exception as exc:
        for path in (info["file"], info["cover"]):
            if path and os.path.exists(path):
                os.remove(path)
        await event.edit(client.getstrings(STRINGS)["failed"].format(str(exc).replace("`", "'")[:150]))
