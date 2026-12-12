import secrets
import string
from TNTSelf import client
from TNTSelf.functions.i18n import get_language

__NAME__ = "Password"
__INFO__ = {"Help": "Generate cryptographically secure passwords with selectable length and count.", "Help_fa": "ساخت رمزهای عبور امن با طول و تعداد دلخواه.", "Commands": {"{CMD}GenPass [Count] [Length]": {"Help": "Generate up to 10 passwords; length defaults to 20 and is capped at 64.", "Help_fa": "ساخت حداکثر ۱۰ رمز؛ طول پیش‌فرض ۲۰ و حداکثر ۶۴ کاراکتر."}}}
client.HELP.update({__NAME__: __INFO__})

def _password(length, alphabet):
    while True:
        value = "".join(secrets.choice(alphabet) for _ in range(length))
        if any(c.islower() for c in value) and any(c.isupper() for c in value) and any(c.isdigit() for c in value) and any(c in string.punctuation for c in value):
            return value

@client.Command(command=r"GenPass(?:\s+(\d{1,2}))?(?:\s+(\d{1,3}))?")
async def generate_password(event):
    count = min(max(int(event.pattern_match.group(1) or 1), 1), 10)
    length = min(max(int(event.pattern_match.group(2) or 20), 8), 64)
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*()-_=+[]{}?"
    values = [_password(length, alphabet) for _ in range(count)]
    fa = get_language("self", account_db=event.client.DB, global_db=client.DB) == "fa"
    title = f"🔐 **{count} رمز امن · طول {length}**" if fa else f"🔐 **{count} SECURE PASSWORD(S) · LENGTH {length}**"
    await event.edit(title + "\n\n" + "\n".join(f"{i}. {value}" for i, value in enumerate(values, 1)))
