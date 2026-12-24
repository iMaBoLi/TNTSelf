"""``.Do``: turn a plain-language request into a TNTSelf command, then run it after confirmation."""
import re
import time

from TNTSelf import client
from TNTSelf.theme import Raw
from TNTSelf.events.Command import HANDLERS
from TNTSelf.functions import aiassist, aihub

__NAME__ = "Do Assistant"
client.HELP.update({__NAME__: {
    "Help": "Give Orders In Plain Language; AI Picks The Right Command.",
    "Commands": {
        "{CMD}Do <Request>": {
            "Help": "Suggest The Command For Your Request, e.g. Do Show The Weather Of Tehran",
            "Note": "Nothing Runs Until You Confirm. Reply To A Message If The Command Needs One."
        },
        "{CMD}DoOk": {"Help": "Run The Suggested Command (Within 5 Minutes)."},
    },
}})

PENDING = {}
TTL = 300


def plugin_list():
    return "\n".join(f"{name}: {info.get('Help', '')}"[:120] for name, info in client.HELP.items()
                     if name != __NAME__)


def command_list(names):
    rows = []
    for name in names:
        for command, info in client.HELP[name].get("Commands", {}).items():
            extra = "; ".join(f"{key} {value}" for key, value in (info.get("Input") or {}).items())
            rows.append(f"{command.replace('{CMD}', client.CMD)} : {info.get('Help', '')} {extra}".strip())
    return "\n".join(rows)[:12000]


def find_handler(text):
    for pattern, handler in HANDLERS:
        match = pattern.search(text)
        if match:
            return match, handler
    return None, None


async def suggest(db, request):
    picked, _ = await aiassist.ask(
        db, "From The Plugin List Choose At Most 4 Plugins That Can Do The User's Request. "
            "Answer Only With Their Exact Names, One Per Line, Or NONE.\n\n" + plugin_list(),
        f"Request: {request}")
    lowered = picked.lower()
    names = [name for name in client.HELP
             if name != __NAME__ and re.search(rf"(?m)^\W*(\d+\W+)?{re.escape(name.lower())}\W*$", lowered)][:4]
    if not names:
        return None
    answer, _ = await aiassist.ask(
        db, "Write The Single Command That Fulfils The User's Request, Using Only The Commands Below. "
            "Replace <...> With Real Values And Keep <On-Off> Values As On Or Off. "
            "Answer With The Command Line Only, Or NONE.\n\n" + command_list(names),
        f"Request: {request}")
    for line in answer.splitlines():
        line = line.strip().strip("`").strip()
        if line.startswith(client.CMD) and not line.lower().startswith(f"{client.CMD}do") and find_handler(line)[0]:
            return line
    return None


@client.Command(command=r"Do\s+([\s\S]+)")
async def do_request(event):
    request = event.pattern_match.group(1).strip()
    reply, key = event.reply_message, (event.client.me.id, event.chat_id)
    await event.edit("**֍ Finding The Command . . .**")

    async def work():
        command = await suggest(event.client.DB, request)
        if not command:
            return await aihub.show(event, f"No Suitable Command Was Found.\n\n֍ Guide: {client.CMD}Help")
        PENDING[key] = (command, reply, time.time())
        await aihub.show(event, f"Suggested Command\n\n{command}\n\n֍ Run It: {client.CMD}DoOk")

    aihub.spawn(event, work())


@client.Command(command="DoOk", allowedits=False)
async def do_confirm(event):
    command, reply, created = PENDING.pop((event.client.me.id, event.chat_id), (None, None, 0))
    if not command or time.time() - created > TTL:
        return await event.edit("**֍ There Is No Command To Run.**")
    reply = event.reply_message or reply
    match, handler = find_handler(command)
    message = await event.client.edit_message_text(event.chat_id, event.id, Raw(command), parse_mode=None)
    message.reply_to_message = reply
    message.reply_to_message_id = reply.id if reply else None
    message.matches = [match]
    await handler(event.client, message)
