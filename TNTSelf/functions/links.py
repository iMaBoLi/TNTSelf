"""Parsing of t.me message links."""
import re

MESSAGE_LINK = re.compile(
    r"(?:https?://)?(?:t|telegram)\.me/(c/\d+|[A-Za-z][\w]{3,31})/(\d+)(?:/(\d+))?(?:\?\S*)?", re.I
)


def parse_message_link(text):
    """Return ``(chat, message_id)`` for a message link, or None. Topic links use the last number."""
    match = MESSAGE_LINK.fullmatch((text or "").strip())
    if not match:
        return None
    chat, first, second = match.groups()
    if chat.lower().startswith("c/"):
        chat = int("-100" + chat[2:])
    return chat, int(second or first)
