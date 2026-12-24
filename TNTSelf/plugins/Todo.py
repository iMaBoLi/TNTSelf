import time

from TNTSelf import client
from TNTSelf.functions.strings import hbold

__NAME__ = "Todo"
__INFO__ = {
    "Help": "To Keep A Simple To-Do List In Self, Add Tasks, Tick Them Off And See What Is Left!",
    "Commands": {
        "{CMD}TodoAdd <Text>": {
            "Help": "To Add A New Task ( Use Several Lines To Add Several Tasks )",
            "Input": {"<Text>": "Task Text"}
        },
        "{CMD}Todo": {
            "Help": "To Show The Task List With Done And Open Marks"
        },
        "{CMD}TodoDone <Num>": {
            "Help": "To Tick A Task As Done Or Open It Again",
            "Input": {"<Num>": "Task Number From The List"}
        },
        "{CMD}TodoDel <Num>": {
            "Help": "To Delete A Task",
            "Input": {"<Num>": "Task Number From The List"}
        },
        "{CMD}TodoClean": {
            "Help": "To Delete All Done Tasks"
        },
        "{CMD}TodoClear": {
            "Help": "To Delete All Tasks"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

KEY = "SELF_TODO"


def render(tasks):
    done = sum(1 for t in tasks if t["done"])
    lines = [f"✅ TO-DO · {done}/{len(tasks)} Done", ""]
    for index, task in enumerate(tasks, 1):
        lines.append(f"{index}. {'✅' if task['done'] else '⬜️'} {task['text']}")
    return "\n".join(lines)[:4000]


@client.Command(command=r"TodoAdd ([\s\S]+)")
async def todoadd(event):
    tasks = event.client.DB.get_key(KEY) or []
    added = 0
    for line in event.pattern_match.group(1).splitlines():
        line = line.strip()
        if line:
            tasks.append({"text": line[:300], "done": False, "time": int(time.time())})
            added += 1
    event.client.DB.set_key(KEY, tasks)
    await event.edit(hbold(render(tasks)), parse_mode="html")


@client.Command(command=r"Todo")
async def todo(event):
    tasks = event.client.DB.get_key(KEY) or []
    if not tasks:
        return await event.edit(hbold("📭 The List Is Empty. Add A Task With TodoAdd."), parse_mode="html")
    await event.edit(hbold(render(tasks)), parse_mode="html")


@client.Command(command=r"TodoDone (\d+)")
async def tododone(event):
    tasks = event.client.DB.get_key(KEY) or []
    number = int(event.pattern_match.group(1))
    if number < 1 or number > len(tasks):
        return await event.edit(hbold(f"❌ Task Not Found. You Have {len(tasks)} Tasks."), parse_mode="html")
    tasks[number - 1]["done"] = not tasks[number - 1]["done"]
    event.client.DB.set_key(KEY, tasks)
    await event.edit(hbold(render(tasks)), parse_mode="html")


@client.Command(command=r"TodoDel (\d+)")
async def tododel(event):
    tasks = event.client.DB.get_key(KEY) or []
    number = int(event.pattern_match.group(1))
    if number < 1 or number > len(tasks):
        return await event.edit(hbold(f"❌ Task Not Found. You Have {len(tasks)} Tasks."), parse_mode="html")
    tasks.pop(number - 1)
    event.client.DB.set_key(KEY, tasks)
    await event.edit(hbold(render(tasks) if tasks else "🗑 Task Deleted. The List Is Empty Now."), parse_mode="html")


@client.Command(command=r"TodoClean")
async def todoclean(event):
    tasks = event.client.DB.get_key(KEY) or []
    left = [t for t in tasks if not t["done"]]
    event.client.DB.set_key(KEY, left)
    await event.edit(hbold(f"🧹 {len(tasks) - len(left)} Done Tasks Deleted. {len(left)} Left."), parse_mode="html")


@client.Command(command=r"TodoClear")
async def todoclear(event):
    count = len(event.client.DB.get_key(KEY) or [])
    event.client.DB.set_key(KEY, [])
    await event.edit(hbold(f"🗑 {count} Tasks Deleted."), parse_mode="html")
