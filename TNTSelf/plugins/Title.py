import re

from pyrogram import enums

from TNTSelf import client

__NAME__ = "Title"
__INFO__ = {
    "Help": "Manage Custom Admin Titles (Ranks) Of Users In Groups: Set, Remove, Inspect And List Them.",
    "Commands": {
        "{CMD}Title <Title>": {
            "Help": "Set A Custom Title For The Replied User.",
            "Reply": ["User"],
            "Note": "Non-admins Are Promoted With No Powers So They Can Hold A Title. Max 16 Characters, No Emoji.",
        },
        "{CMD}Title <User> <Title>": {
            "Help": "Set A Custom Title For A User.",
            "Input": {"<User>": "UserID Or UserName", "<Title>": "Title Text (Max 16 Characters)"},
        },
        "{CMD}DelTitle [User]": {
            "Help": "Remove The Custom Title Of The Replied Or Given User (They Stay Admin).",
            "Reply": ["User"],
        },
        "{CMD}TitleInfo [User]": {
            "Help": "Show A User's Role, Title And Admin Powers In This Group.",
            "Reply": ["User"],
        },
        "{CMD}Titles": {"Help": "List The Owner And Every Admin With Their Custom Title."},
        "{CMD}TitleAll <Title>": {
            "Help": "Set The Same Title For Every Admin That Has No Title Yet.",
            "Note": "Only Admins Without A Title Are Changed, And Only Those You Are Allowed To Edit.",
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notacs": "**{STR} You Do Not Have Access To Set Titles!**",
    "usage": "**{STR} Reply To A User Or Write** `Title <UserID/UserName> <Title>`**!**",
    "long": "**{STR} The Title Is Too Long!** Telegram Allows 16 Characters.",
    "emoji": "**{STR} Titles Cannot Contain Emoji!**",
    "baduser": "**{STR} User Not Found!** ( `{}` )",
    "nouser": "**{STR} Reply To A User Or Write** `<UserID/UserName>`**!**",
    "done": "**{STR} The Title Of** {} **Was Set To** ( `{}` )**!**",
    "removed": "**{STR} The Title Of** {} **Was Removed!**",
    "notadmin": "**{STR}** {} **Is Not An Admin!**",
    "owner": "**{STR} The Group Owner's Title Can Only Be Changed By The Owner!**",
    "error": "**{STR} Could Not Edit The Title Of** {}**!**\n**֍ Error:** ( `{}` )",
    "none": "**{STR} This Group Has No Admins!**",
    "list": "**֍ Admin Titles Of This Group:**\n\n{}",
    "info": "**{STR} Title Info**\n\n**֍ User:** {}\n**֍ Role:** `{}`\n**֍ Title:** `{}`\n**֍ Powers:** {}",
    "allstart": "**{STR} Setting** ( `{}` ) **For Admins Without A Title...**",
    "alldone": "**{STR} Title** ( `{}` ) **Was Set For** `{}` **Admins!** (`{}` Failed)",
}

EMOJI = re.compile(
    "[\U0001F300-\U0001FAFF\u2600-\u27BF\U0001F000-\U0001F2FF\u2B00-\u2BFF\u200d\ufe0f]"
)
POWERS = {
    "can_change_info": "Info",
    "can_delete_messages": "Delete",
    "can_restrict_members": "Ban",
    "can_invite_users": "Invite",
    "can_pin_messages": "Pin",
    "can_manage_video_chats": "VC",
    "can_promote_members": "Add Admins",
    "can_manage_topics": "Topics",
}
ROLES = {
    enums.ChatMemberStatus.OWNER: "Owner",
    enums.ChatMemberStatus.ADMINISTRATOR: "Admin",
    enums.ChatMemberStatus.MEMBER: "Member",
}


def _valid_title(title):
    """Return an error key or None."""
    if len(title) > 16:
        return "long"
    if EMOJI.search(title):
        return "emoji"
    return None


async def _resolve(event, token=None):
    """Find the target user from the reply or from an ID/username token."""
    if token is None and event.is_reply:
        return await event.client.get_users(event.reply_message.sender_id)
    if token is None:
        return None
    token = token.strip()
    if token.startswith("https://t.me/"):
        token = token.rsplit("/", 1)[-1]
    try:
        return await event.client.get_users(int(token) if token.lstrip("-").isdigit() else token.lstrip("@"))
    except Exception:
        return None


async def _split_args(event, raw, need_title=True):
    """Return (target_token, title). With a reply the whole text is the title."""
    if event.is_reply:
        return None, raw
    if not need_title:
        return (raw.split(None, 1)[0] if raw else None), ""
    parts = raw.split(None, 1)
    if len(parts) < 2:
        return None, ""
    return parts[0], parts[1].strip()


async def _guard(event):
    if not event.is_group:
        await event.edit(client.STRINGS["only"]["Group"])
        return False
    if not await event.checkAdmin(add_admins=True):
        await event.edit(client.getstrings(STRINGS)["notacs"])
        return False
    return True


async def _apply(event, user, title):
    """Promote if needed, then set the title. Returns an error key/text or None."""
    member = await event.client.get_chat_member(event.chat_id, user.id)
    if member.status == enums.ChatMemberStatus.OWNER:
        return "owner"
    if member.status != enums.ChatMemberStatus.ADMINISTRATOR:
        if not title:
            return "notadmin"
        await event.client.promote_chat_member(event.chat_id, user.id)
    await event.client.set_administrator_title(event.chat_id, user.id, title)
    return None


@client.Command(command=r"Title(?:\s+([\s\S]+))?")
async def settitle(event):
    await event.edit(client.STRINGS["wait"])
    if not await _guard(event):
        return
    strings = client.getstrings(STRINGS)
    raw = (event.pattern_match.group(1) or "").strip()
    token, title = await _split_args(event, raw)
    if not title or (not event.is_reply and not token):
        return await event.edit(strings["usage"])
    problem = _valid_title(title)
    if problem:
        return await event.edit(strings[problem])
    user = await _resolve(event, token)
    if not user:
        return await event.edit(strings["baduser"].format(token or "reply"))
    mention = client.functions.mention(user)
    try:
        result = await _apply(event, user, title)
    except Exception as error:
        return await event.edit(strings["error"].format(mention, error))
    if result:
        return await event.edit(strings[result].format(mention))
    await event.edit(strings["done"].format(mention, title))


@client.Command(command=r"DelTitle(?:\s+(\S+))?")
async def deltitle(event):
    await event.edit(client.STRINGS["wait"])
    if not await _guard(event):
        return
    strings = client.getstrings(STRINGS)
    token = (event.pattern_match.group(1) or "").strip() or None
    if token is None and not event.is_reply:
        return await event.edit(strings["nouser"])
    user = await _resolve(event, token)
    if not user:
        return await event.edit(strings["baduser"].format(token or "reply"))
    mention = client.functions.mention(user)
    try:
        result = await _apply(event, user, "")
    except Exception as error:
        return await event.edit(strings["error"].format(mention, error))
    if result:
        return await event.edit(strings[result].format(mention))
    await event.edit(strings["removed"].format(mention))


@client.Command(command=r"TitleInfo(?:\s+(\S+))?")
async def titleinfo(event):
    await event.edit(client.STRINGS["wait"])
    if not event.is_group:
        return await event.edit(client.STRINGS["only"]["Group"])
    strings = client.getstrings(STRINGS)
    token = (event.pattern_match.group(1) or "").strip() or None
    user = await _resolve(event, token) if (token or event.is_reply) else event.client.me
    if not user:
        return await event.edit(strings["baduser"].format(token or "reply"))
    try:
        member = await event.client.get_chat_member(event.chat_id, user.id)
    except Exception as error:
        return await event.edit(strings["error"].format(client.functions.mention(user), error))
    role = ROLES.get(member.status, str(member.status.name).title())
    title = getattr(member, "custom_title", None) or "-"
    privileges = getattr(member, "privileges", None)
    powers = "-"
    if privileges:
        names = [label for attr, label in POWERS.items() if getattr(privileges, attr, False)]
        powers = ", ".join(names) or "None"
    await event.edit(strings["info"].format(client.functions.mention(user), role, title, powers))


@client.Command(command="Titles")
async def titles(event):
    await event.edit(client.STRINGS["wait"])
    if not event.is_group:
        return await event.edit(client.STRINGS["only"]["Group"])
    strings = client.getstrings(STRINGS)
    rows = []
    try:
        async for member in event.client.get_chat_members(
            event.chat_id, filter=enums.ChatMembersFilter.ADMINISTRATORS
        ):
            if not member.user or member.user.is_deleted:
                continue
            icon = "👑" if member.status == enums.ChatMemberStatus.OWNER else ("🤖" if member.user.is_bot else "🛡")
            title = getattr(member, "custom_title", None)
            rows.append(f"{icon} {client.functions.mention(member.user)} : `{title or '-'}`")
    except Exception as error:
        return await event.edit(strings["error"].format("admins", error))
    if not rows:
        return await event.edit(strings["none"])
    await event.edit(strings["list"].format("\n".join(rows[:80])))


@client.Command(command=r"TitleAll ([\s\S]+)")
async def titleall(event):
    await event.edit(client.STRINGS["wait"])
    if not await _guard(event):
        return
    strings = client.getstrings(STRINGS)
    title = event.pattern_match.group(1).strip()
    problem = _valid_title(title)
    if problem:
        return await event.edit(strings[problem])
    await event.edit(strings["allstart"].format(title))
    done = failed = 0
    async for member in event.client.get_chat_members(
        event.chat_id, filter=enums.ChatMembersFilter.ADMINISTRATORS
    ):
        if member.status != enums.ChatMemberStatus.ADMINISTRATOR or getattr(member, "custom_title", None):
            continue
        if not member.user or member.user.is_bot:
            continue
        try:
            await event.client.set_administrator_title(event.chat_id, member.user.id, title)
            done += 1
        except Exception:
            failed += 1
    await event.edit(strings["alldone"].format(title, done, failed))
