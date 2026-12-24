from html import escape
import re

STRINGS = {
    "wait": "**֍ Please Wait . . .**",
    "setup": "**֍ The NTN Self Has Been Start Now!**\n\n**֍ Manager :** {}\n\n**֍ Users:**\n{}\n**֍ Version:** `{}`",
    "limitcommand": "**֍ Sorry, Please Wait ( `{}` ) Seconds And Try Again!**",
    "subscribe": "**֍ Please Join To Channels For Use From TNTSelf Manager Bot ...**\n\n{}\n\n**֍ After Join Click Again:** /start",
    "notbot": "**֍ You Have Not Added Your Custom Bot!**\n**- Please Add It And Then Submit The Command!**",
    "On": "Activated (✔️)",
    "Off": "Deactivated (✖️)",
    "LargeSize": "**֍ The File Size Must Be Less Than From:** ( `{}` )",
    "NotAccessCallBack": "🚫 You Are Not Access To The Bot!",
    "OtherCallback": "🚫 This Button Is Not Created For You!",
    "ErrorCallback": "🚫 This Is Not Working!",
    "OtherInline": "**֍ This Is Not Created For You!**\n\n**֍ Don't Use From Bot!**",
    "only": {
        "Pv": "**֍ Please Use This Command Only In Private Chats!**",
        "Group": "**֍ Please Use This Command Only In Groups!**",
        "Channel": "**֍ Please Use This Command Only In Channels!**",
        "GrCh": "**֍ Please Use This Command Only In Groups Or Channels!**",
    },
    "reply": "**֍ Please Reply To {}!**",
    "replytext": "**֍ Please Reply To A Text Message!**",
    "replymedia": "**֍ Please Reply To A Media!**",
    "user": {
        "all": "**֍ Please Reply To User Or Enter UserID - Username Or Send In Pv!**",
        "reply": "**֍ Please Reply To User!**",
        "replyid": "**֍ Please Reply To User Or Enter UserID - Username!**",
    },
    "chat": {
        "all": "**֍ Please Enter ChatID - ChatUsername Or Send In The Chat!**",
        "id": "**֍ Please Enter ChatID - ChatUsername!**",
    },
    "inline": {
        "On": "﹝ ✅ ﹞",
        "Off": "﹝ ❌ ﹞",
        "Yes": "Yes ✅",
        "No": "No ❌",
        "Close": "🚫 Close 🚫",
        "NextPage": "Next ▶️",
        "BackPage": "◀️ Back",
        "Home": "Home 🏠",
        "Back": "🔙 Back",
        "Delete": "🗑️ Delete 🗑️",
        "Clean": "🗑️ Clean 🗑️",
        "Show": "💡 This Button Is Only For Show!",
    },
    "progress": {
        "Text": "`{}`\n\n{}[ `{}` ] `{}%`\n\n**֍ Size:** ( `{}` ) - ( `{}` )\n**֍ Speed:** ( `{}` )\n**֍ ETA:** ( `{}` )\n**֍ Duration:** ( `{}` )",
        "Down": "📥 Downloading",
        "Up": "📤 Uploading",
    },
}

LEADING_EMOJI = re.compile(
    "^(?:[\U0001F000-\U0001FAFF\u2139\u2300-\u23FF\u2600-\u27BF\u2B00-\u2BFF][\uFE0F\u200D]*)+ *")


SUB_LABEL = re.compile(r"(?m)^([ \t]*)(֍ [^:\n&]{1,40}:)")


def hbold(text):
    """Themed bold first line and bold sub-line labels for messages whose content must not be parsed as Markdown (send with parse_mode="html")."""
    text = str(text)
    if text.startswith("**"):
        text = text.replace("**", "", 2)
    head, sep, tail = text.removeprefix("֍ ").partition("\n")
    head = LEADING_EMOJI.sub("", head)
    tail = SUB_LABEL.sub(r"\1<b>\2</b>", escape(tail, quote=False))
    return f"<b>֍ {escape(head, quote=False)}</b>{sep}{tail}"


def themed(text):
    """Bold the first line of a bot message and add the theme symbol, unless it is already styled."""
    if not isinstance(text, str):
        return text
    head, sep, tail = text.partition("\n")
    if ("**" in head or re.search(r"<(b|i|a|code|pre|blockquote)[ >]", head)
            or head.count("`") % 2 or not any(char.isalpha() for char in head)):
        return text
    head = LEADING_EMOJI.sub("", head)
    mark = "" if head.startswith("֍") else "֍ "
    return f"**{mark}{head}**{sep}{tail}"
