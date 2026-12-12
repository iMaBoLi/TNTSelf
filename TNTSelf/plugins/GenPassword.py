import secrets, string
from TNTSelf import client
from TNTSelf.functions.i18n import get_language

__NAME__="Password"
__INFO__={"Help":"Generate strong passwords with configurable length, count and character sets.","Help_fa":"ساخت رمزهای امن با تنظیم طول، تعداد و نوع نویسه‌ها.","Commands":{"{CMD}GenPass [Count] [Length] [Options]":{"Help":"Options: no-symbols, no-ambiguous. Count 1-10, length 8-128.","Help_fa":"گزینه‌ها: no-symbols و no-ambiguous؛ تعداد ۱ تا ۱۰ و طول ۸ تا ۱۲۸."}}}
client.HELP.update({__NAME__:__INFO__})

@client.Command(command=r"GenPass(?:\s+(\d{1,2}))?(?:\s+(\d{1,3}))?(?:\s+(.*))?")
async def genpass(event):
    count=min(max(int(event.pattern_match.group(1) or 1),1),10)
    length=min(max(int(event.pattern_match.group(2) or 24),8),128)
    opts=set((event.pattern_match.group(3) or "").lower().split())
    alphabet=string.ascii_letters+string.digits
    if "no-symbols" not in opts: alphabet+= "!@#$%^&*()-_=+[]{}:,.?"
    if "no-ambiguous" in opts: alphabet=alphabet.translate(str.maketrans("0O1lI",""))
    groups=[string.ascii_lowercase,string.ascii_uppercase,string.digits]
    if "no-symbols" not in opts: groups.append("!@#$%^&*()-_=+[]{}:,.?")
    rows=[]
    for _ in range(count):
        chars=[secrets.choice(g) for g in groups]
        chars += [secrets.choice(alphabet) for _ in range(length-len(chars))]
        secrets.SystemRandom().shuffle(chars)
        rows.append("".join(chars))
    fa=get_language("self",account_db=event.client.DB,global_db=client.DB)=="fa"
    title=f"🔐 **{count} رمز امن · {length} نویسه**" if fa else f"🔐 **{count} SECURE PASSWORDS · {length} CHARACTERS**"
    await event.edit(title+"\n\n"+"\n".join(f"{i}. `{v}`" for i,v in enumerate(rows,1)))
