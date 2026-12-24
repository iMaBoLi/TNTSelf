"""Telethon-style ``ChatAction`` / ``UserUpdate`` events on top of Kurigram handlers."""
from traceback import format_exc

from pyrogram import enums, filters, raw
from pyrogram.handlers import ChatMemberUpdatedHandler, MessageHandler, RawUpdateHandler

from TNTSelf.guard import guarded
from TNTSelf import client


class ActionEvent:
    """Small event object handed to plugin callbacks."""

    def __init__(self, app, chat_id, chat=None, user=None, users=None, **flags):
        self.client = app
        self.chat_id = chat_id
        self.chat = chat
        self.user = user
        self.users = users or ([user] if user else [])
        self.user_id = user.id if user else None
        self.user_ids = [u.id for u in self.users]
        self.user_joined = flags.get("user_joined", False)
        self.user_left = flags.get("user_left", False)
        self.user_kicked = flags.get("user_kicked", False)
        self.added_by = flags.get("added_by")
        self.action = flags.get("action")
        self.message = flags.get("message")

    @property
    def is_self(self):
        return bool(self.user and self.user.id == getattr(self.client.me, "id", None))

    async def get_user(self):
        return self.user

    async def get_users(self):
        return self.users

    async def get_chat(self):
        if self.chat is None:
            self.chat = await self.client.get_chat(self.chat_id)
        return self.chat

    async def respond(self, *args, **kwargs):
        return await self.client.send_message(self.chat_id, *args, **kwargs)


def _guard(func, label):
    async def wrapper(app, update):
        try:
            event = await _adapt(app, update, label)
            if event is not None:
                await guarded(func(event))
        except Exception:
            error = format_exc()
            client.LOGS.error("%s handler failed:\n%s", label, error)
            try:
                await client.bot.send_message(client.REALM, f"**֍ Error In {label}!**\n\n`{error[-3500:]}`")
            except Exception:
                pass
    return wrapper


async def _adapt(app, update, label):
    if label == "ChatAction":
        if isinstance(update, ActionEvent):
            return update
        message = update
        if message.new_chat_members:
            added_by = message.from_user if message.from_user and message.from_user.id not in \
                [u.id for u in message.new_chat_members] else None
            return ActionEvent(app, message.chat.id, message.chat, message.new_chat_members[0],
                               message.new_chat_members, user_joined=True, added_by=added_by, message=message)
        if message.left_chat_member:
            user = message.left_chat_member
            kicked = bool(message.from_user and message.from_user.id != user.id)
            return ActionEvent(app, message.chat.id, message.chat, user, [user],
                               user_left=not kicked, user_kicked=kicked, message=message)
        return None
    if label == "MemberUpdate":
        old, new = update.old_chat_member, update.new_chat_member
        member = new or old
        if member is None or member.user is None:
            return None
        gone = (enums.ChatMemberStatus.LEFT, enums.ChatMemberStatus.BANNED)
        was_in = old is not None and old.status not in gone
        is_in = new is not None and new.status not in gone
        flags = {}
        if is_in and not was_in:
            flags.update(user_joined=True, added_by=update.from_user
                         if update.from_user and update.from_user.id != member.user.id else None)
        elif was_in and not is_in:
            kicked = bool(update.from_user and update.from_user.id != member.user.id)
            flags.update(user_left=not kicked, user_kicked=kicked)
        else:
            return None
        return ActionEvent(app, update.chat.id, update.chat, member.user, [member.user], **flags)
    return None


def ChatAction():
    """Join/leave service messages (other people joining or leaving a group)."""
    def decorator(func):
        wrapper = _guard(func, "ChatAction")
        client.add_user_handler(MessageHandler(wrapper, filters.new_chat_members | filters.left_chat_member))
        return func
    return decorator


def MemberUpdate():
    """Participant changes delivered as chat-member updates (e.g. the account itself being removed)."""
    def decorator(func):
        wrapper = _guard(func, "MemberUpdate")
        client.add_user_handler(ChatMemberUpdatedHandler(wrapper))
        return func
    return decorator


_TYPING = {
    "SendMessageTypingAction": "typing",
    "SendMessageGamePlayAction": "game",
    "SendMessageUploadPhotoAction": "photo",
    "SendMessageUploadAudioAction": "audio",
    "SendMessageUploadVideoAction": "video",
    "SendMessageUploadDocumentAction": "file",
    "SendMessageChooseStickerAction": "sticker",
    "SendMessageChooseContactAction": "contact",
    "SendMessageGeoLocationAction": "location",
    "SendMessageRecordVideoAction": "record-video",
    "SendMessageRecordAudioAction": "record-audio",
    "SendMessageRecordRoundAction": "record-round",
    "SendMessageUploadRoundAction": "round",
}


def UserAction():
    """Typing / recording / uploading indicators of other users."""
    def decorator(func):
        async def wrapper(app, update, users, chats):
            try:
                if isinstance(update, raw.types.UpdateUserTyping):
                    user_id, chat_id = update.user_id, update.user_id
                elif isinstance(update, raw.types.UpdateChatUserTyping):
                    from pyrogram.utils import get_peer_id
                    user_id, chat_id = get_peer_id(update.from_id), -update.chat_id
                elif isinstance(update, raw.types.UpdateChannelUserTyping):
                    from pyrogram.utils import get_peer_id
                    user_id, chat_id = get_peer_id(update.from_id), int(f"-100{update.channel_id}")
                else:
                    return
                name = _TYPING.get(type(update.action).__name__)
                if not name:
                    return
                event = ActionEvent(app, chat_id, action=name)
                event.user_id = user_id
                await guarded(func(event))
            except Exception:
                client.LOGS.error("UserAction handler failed:\n%s", format_exc())
        client.add_user_handler(RawUpdateHandler(wrapper))
        return func
    return decorator
