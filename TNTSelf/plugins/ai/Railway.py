"""Railway Agent inside Telegram.

Talks to Railway's public GraphQL API the way `railway agent` in the official CLI
does (railwayapp/cli, src/commands/agent.rs): cloudAgentTaskDispatch starts a turn,
cloudAgentTask is polled until it settles, cloudAgentTaskRespond answers approvals.
Accounts, conversations and every message are kept in the per-user database.
Conversations are shared by all accounts: whenever a new Railway session is needed
(another account or project, a lost or failed agent, /RwNew), the saved history is
handed to the new agent so it continues where the work stopped.
"""
from html import escape
import asyncio
import html
import os
import re
import time

import aiohttp

from TNTSelf import client
from TNTSelf.functions.strings import hbold

__NAME__ = "Railway"
__INFO__ = {
    "Help": "Use The Railway Agent As An AI Assistant Inside Telegram, With Several Accounts And Saved History.",
    "Commands": {
        "{CMD}RwLogin <Token> [Name]": {"Help": "Add A Railway Account (Account Token From railway.com/account/tokens)."},
        "{CMD}RwAccounts": {"Help": "List Saved Accounts."},
        "{CMD}RwUse <Name>": {"Help": "Switch The Active Account."},
        "{CMD}RwLogout <Name>": {"Help": "Remove An Account Token (Its Chat History Stays)."},
        "{CMD}RwProjects": {"Help": "List The Projects Of The Active Account."},
        "{CMD}RwProject <Number> [Environment]": {"Help": "Optional: Change The Project (One Is Chosen Or Created Automatically)."},
        "{CMD}Rw <Text>": {"Help": "Ask The Agent. Reply To A Message To Include It."},
        "{CMD}RwChat <On/Off>": {"Help": "In This Chat, Send Every Message You Write To The Agent."},
        "{CMD}RwNew": {"Help": "Start A New Conversation That Remembers The Previous One."},
        "{CMD}RwNew Clean": {"Help": "Start A New Conversation Without Any Memory."},
        "{CMD}RwChats": {"Help": "List Saved Conversations."},
        "{CMD}RwOpen <Number>": {"Help": "Continue A Saved Conversation."},
        "{CMD}RwAllow": {"Help": "Approve The Action The Agent Is Waiting On."},
        "{CMD}RwDeny": {"Help": "Reject The Action The Agent Is Waiting On."},
        "{CMD}RwStop": {"Help": "Stop The Running Request."},
        "{CMD}RwLast": {"Help": "Fetch The Answer Of The Last Request."},
        "{CMD}RwExport [All]": {"Help": "Send The Chat History As A Themed HTML File."},
    },
}
client.HELP.update({__NAME__: __INFO__})

API = "https://backboard.railway.com/graphql/v2"
AGENT_NAME = "railway-agent"  # the agent `railway agent` shares per environment
MARK = "🚆"  # starts every message of this plugin, so chat mode never answers itself
POLL_SECONDS = 3
WAIT_LIMIT = 15 * 60
CHUNK = 3500
FINISHED = ("COMPLETED", "FAILED", "CANCELLED")
HANDOFF_ENTRIES = 30  # the API takes up to 32 context entries, one is kept for a quoted reply
HANDOFF_CHARS = 16000
HANDOFF_ENTRY_CHARS = 2000
PROJECT_NAME = "TNTSelf Agent"  # the project made when there is no obvious one to use

ME = "query { me { id name email } }"
PROJECTS = """query {
  me { workspaces { name projects(first: 500) { edges { node {
    id name deletedAt environments { edges { node { id name canAccess } } } } } } } }
  externalWorkspaces { name projects {
    id name deletedAt environments { edges { node { id name canAccess } } } } }
}"""
WORKSPACES = "query { me { workspaces { id name } } }"
CREATE_PROJECT = """mutation($input: ProjectCreateInput!) {
  projectCreate(input: $input) { id name environments { edges { node { id name canAccess } } } }
}"""
AGENTS = """query($environmentId: ID!) {
  cloudAgents(environmentId: $environmentId, mine: true) { id name createdAt }
}"""
DISPATCH = """mutation($input: CloudAgentTaskDispatchInput!) {
  cloudAgentTaskDispatch(input: $input) { taskId cloudAgentId sessionId dashboardRunUrl }
}"""
TASK = """query($cloudAgentId: String!, $sessionId: String!, $taskId: String) {
  cloudAgentTask(cloudAgentId: $cloudAgentId, sessionId: $sessionId, taskId: $taskId) {
    status text error
    pendingInteractions { requestId tool message actions }
    progress { steps tools }
  }
}"""
RESPOND = """mutation($input: CloudAgentTaskRespondInput!) {
  cloudAgentTaskRespond(input: $input) { taskId outcome }
}"""
CANCEL = """mutation($taskId: String!) {
  cloudAgentTaskCancel(taskId: $taskId) { taskId status }
}"""

_LOCKS = {}
_RUNNING = set()


class RailwayError(Exception):
    pass


async def _gql(token, query, variables=None):
    headers = {"Authorization": f"Bearer {token}", "User-Agent": "TNTSelf"}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=45), headers=headers) as session:
        async with session.post(API, json={"query": query, "variables": variables or {}}) as response:
            try:
                data = await response.json(content_type=None)
            except ValueError:
                data = None
            status = response.status
    if isinstance(data, dict) and data.get("errors"):
        raise RailwayError(data["errors"][0].get("message", "Unknown API Error"))
    if status >= 400 or not isinstance(data, dict):
        raise RailwayError(f"Railway API Returned HTTP {status}")
    return data["data"]


def _why(exc):
    return (str(exc) or type(exc).__name__)[:600]


# ---------------------------------------------------------------- storage

def _accounts(db):
    return db.get_key("RAILWAY_ACCOUNTS") or {}


def _active(db):
    accounts = _accounts(db)
    name = (db.get_key("RAILWAY_ACTIVE") or {}).get("name")
    return (name, accounts[name]) if name in accounts else (None, None)


def _set_account(db, name, **fields):
    accounts = _accounts(db)
    if name in accounts:
        accounts[name].update(fields)
        db.set_key("RAILWAY_ACCOUNTS", accounts)


def _chats(db):
    chats = db.get_key("RAILWAY_CHATS")
    return _import_chats(db) if chats is None else chats


def _import_chats(db):
    """Merge the conversations older versions saved separately for each account."""
    prefix = "RAILWAY_CHATS_"
    old = [(key[len(prefix):], chat) for key in list(db.cache) if key.startswith(prefix)
           for chat in db.get_key(key) or []]
    active = (db.get_key("RAILWAY_ACTIVE") or {}).get("name")
    chats = []
    for cid, (name, chat) in enumerate(sorted(old, key=lambda pair: pair[1]["created"]), 1):
        rows = db.get_key(f"RAILWAY_LOG_{name}_{chat['id']}") or []
        db.set_key(f"RAILWAY_LOG_{cid}", rows)
        if name == active and _accounts(db).get(name, {}).get("chat") == chat["id"]:
            db.set_key("RAILWAY_CHAT", cid)
        chats.append({**chat, "id": cid, "account": name, "parent": None})
    db.set_key("RAILWAY_CHATS", chats)
    return chats


def _chat(db, cid):
    return next((chat for chat in _chats(db) if chat["id"] == cid), None)


def _set_chat(db, cid, **fields):
    chats = _chats(db)
    for chat in chats:
        if chat["id"] == cid:
            chat.update(fields)
    db.set_key("RAILWAY_CHATS", chats)


def _new_chat(db, parent=None):
    chats = _chats(db)
    cid = max((chat["id"] for chat in chats), default=0) + 1
    chat = {"id": cid, "title": "", "created": int(time.time()), "parent": parent,
            "account": None, "project_id": None, "project": "", "env_id": None, "env": "",
            "agent_id": None, "session_id": None, "task_id": None,
            "logged_task": None, "pending": [], "asked": [], "stale": False}
    db.set_key("RAILWAY_CHATS", chats + [chat])
    db.set_key("RAILWAY_CHAT", cid)
    return chat


def _current_chat(db):
    _chats(db)  # imports old conversations before the current one is looked up
    return _chat(db, db.get_key("RAILWAY_CHAT"))


def _history(db, cid):
    return db.get_key(f"RAILWAY_LOG_{cid}") or []


def _log(db, cid, role, text):
    rows = _history(db, cid)
    rows.append({"role": role, "text": text, "ts": int(time.time())})
    db.set_key(f"RAILWAY_LOG_{cid}", rows)


# ---------------------------------------------------------------- continuity

def _bind(db, cid, name, account):
    """Point the conversation at this account and project, dropping a session it cannot continue."""
    chat = _chat(db, cid)
    moved = (chat["account"], chat["env_id"]) != (name, account["env_id"])
    if not moved and not chat.get("stale"):
        return
    if moved and chat["account"]:
        _log(db, cid, "system", f"Moved From Account {chat['account']} ({chat['project']} · {chat['env']}) "
                                f"To Account {name} ({account['project']} · {account['env']}).")
    _set_chat(db, cid, account=name, project_id=account["project_id"], project=account["project"],
              env_id=account["env_id"], env=account["env"], agent_id=None, session_id=None,
              task_id=None, logged_task=None, pending=[], asked=[], stale=False)


async def _collect(db, cid):
    """Save what happened to a request nobody was following (restart, timeout) before moving on."""
    chat = _chat(db, cid)
    account = _accounts(db).get(chat["account"])
    task_id = chat["task_id"]
    if not (account and task_id and chat["agent_id"] and chat["session_id"]) or chat["logged_task"] == task_id:
        return
    try:
        task = (await _gql(account["token"], TASK, {
            "cloudAgentId": chat["agent_id"], "sessionId": chat["session_id"],
            "taskId": task_id}))["cloudAgentTask"]
    except (aiohttp.ClientError, asyncio.TimeoutError, RailwayError):
        task = None
    status = (task or {}).get("status")
    if status == "AWAITING_INPUT":
        return  # the question is already in the history
    if status in FINISHED:
        _log(db, cid, "agent" if status == "COMPLETED" else "system",
             task.get("text") or task.get("error") or status)
        _set_chat(db, cid, logged_task=task_id)
    else:
        _log(db, cid, "system", "The Result Of The Last Request Is Unknown; It May Still Be Running.")


def _handoff(db, cid):
    """Earlier turns as context entries: the original request and the newest messages."""
    rows, seen = [], set()
    chat = _chat(db, cid)
    while chat and chat["id"] not in seen:
        seen.add(chat["id"])
        rows = _history(db, chat["id"]) + rows
        chat = _chat(db, chat.get("parent"))
    if not rows:
        return []

    def entry(row):
        text = row["text"]
        if len(text) > HANDOFF_ENTRY_CHARS:  # keep both ends: conclusions come last
            half = HANDOFF_ENTRY_CHARS // 2
            text = text[:half] + "\n[...]\n" + text[-half:]
        return {"type": "message", "role": row["role"], "text": f"{_WHO.get(row['role'], 'System')}: {text}"}

    intro = {"type": "message", "text": (
        "Handoff: you are a new agent taking over ongoing work from an earlier conversation. "
        "The Messages Below Are Its Saved History, Oldest First. Continue From Where It Stopped, "
        "do not repeat finished steps, and check the current state before changing anything. "
        "Files Or Services Made Under Another Account Or Project May Not Exist Here.")}
    first = next((row for row in rows if row["role"] == "user"), rows[0])
    head = entry(first)
    budget, recent = HANDOFF_CHARS - len(head["text"]), []
    for row in reversed(rows):
        item = entry(row)
        budget -= len(item["text"])
        if budget < 0 or len(recent) >= HANDOFF_ENTRIES - 2:
            break
        recent.append(item)
    recent.reverse()
    if not any(row is first for row in rows[len(rows) - len(recent):]):
        recent.insert(0, head)
    return [intro] + recent


# ---------------------------------------------------------------- formatting

def _inline(line):
    """Bold, links and code spans of an already escaped line."""
    codes = []

    def keep(match):
        codes.append(match[1])
        return f"\x00{len(codes) - 1}\x00"

    line = re.sub(r"`([^`\n]+)`", keep, line)
    line = re.sub(r"\[([^\]\n]+)\]\((https?://[^\s)]+)\)", r'<a href="\2">\1</a>', line)
    line = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line)
    return re.sub("\x00(\\d+)\x00", lambda m: f"<code>{codes[int(m[1])]}</code>", line)


def _markup(text, web=False):
    """The agent's Markdown as Telegram HTML, or as page HTML when ``web``."""
    out, code = [], None

    def block(lines):
        body = html.escape("\n".join(lines))
        return f'<pre dir="ltr"><code>{body}</code></pre>' if web else f"<pre>{body}</pre>"

    for line in str(text).replace("\x00", "").split("\n"):
        if line.lstrip().startswith("```"):
            if code is None:
                code = []
            else:
                out.append(block(code))
                code = None
            continue
        if code is not None:
            code.append(line)
            continue
        line = html.escape(line)
        heading = re.match(r"^\s{0,3}#{1,6}\s+(.*)$", line)
        if heading:
            title = _inline(heading[1].replace("**", ""))
            out.append(f'<h3 dir="auto">{title}</h3>' if web else f"<b>{title}</b>")
            continue
        line = _inline(re.sub(r"^(\s*)[-*]\s+", r"\1• ", line))
        if web:
            line = f'<div class="line" dir="auto">{line}</div>' if line.strip() else '<div class="gap"></div>'
        out.append(line)
    if code is not None:
        out.append(block(code))
    return ("" if web else "\n").join(out)


def _split(text):
    """Cut at line ends, closing and reopening a code block that is cut in two."""
    chunks, lines, length, fence = [], [], 0, False
    for raw in str(text).split("\n"):
        for start in range(0, len(raw) or 1, 3000):
            line = raw[start:start + 3000]
            if lines and length + len(line) > CHUNK:
                chunks.append("\n".join(lines + (["```"] if fence else [])))
                lines, length = (["```"] if fence else []), 0
            lines.append(line)
            length += len(line) + 1
            if line.lstrip().startswith("```"):
                fence = not fence
    chunks.append("\n".join(lines))
    return chunks


async def _put(send, chunk):
    try:
        return await send(f"{MARK} {_markup(chunk)}", parse_mode="html", link_preview=False)
    except Exception:  # Telegram refused the formatting: send it as written.
        return await send(f"{MARK} {chunk}"[:4096], parse_mode="")


async def _show(message, text):
    """Put an answer into ``message``, continuing in replies when it is long."""
    chunks = _split(text)
    await _put(message.edit, chunks[0])
    for chunk in chunks[1:]:
        await _put(message.reply, chunk)


def _html(text):
    """A themed note that still starts with MARK, so chat mode recognises it."""
    return hbold(text).replace("<b>", f"<b>{MARK} ", 1)


async def _note(event, text, reply=False):
    send = event.reply if reply else event.edit
    return await send(_html(text), parse_mode="html")


# ---------------------------------------------------------------- agent turns

def _lock(app, cid):
    return _LOCKS.setdefault((id(app), cid), asyncio.Lock())


def _spawn(coroutine):
    """Run a long request without holding a Telegram dispatcher worker."""
    task = asyncio.create_task(coroutine)
    _RUNNING.add(task)
    task.add_done_callback(_RUNNING.discard)


async def _background(app, status, cid, work):
    async with _lock(app, cid):
        try:
            await work()
        except Exception as exc:
            client.LOGS.warning("Railway request failed: %s", _why(exc))
            _log(app.DB, cid, "system", "Error: " + _why(exc))
            await _show(status, "**֍ Railway:** " + _why(exc))


async def _find_agent(token, env_id):
    data = await _gql(token, AGENTS, {"environmentId": env_id})
    agents = [agent for agent in data["cloudAgents"] if agent["name"] == AGENT_NAME]
    return min(agents, key=lambda agent: agent["createdAt"])["id"] if agents else None


async def _dispatch(token, db, cid, prompt, quoted):
    history = _handoff(db, cid)
    for index in range(len(history) - 1, 0, -1):
        if history[index].get("role") == "user":
            del history[index]  # the request being sent is the prompt itself
            break
    for retry in (True, False):
        chat = _chat(db, cid)
        try:
            agent_id = chat["agent_id"] or await _find_agent(token, chat["env_id"])
            data = {"projectId": chat["project_id"], "environmentId": chat["env_id"],
                    "prompt": prompt, "interactive": True}
            if agent_id:
                data["cloudAgentId"] = agent_id
            else:
                data["agentName"] = AGENT_NAME
            context = []
            if chat["session_id"]:
                data["sessionId"] = chat["session_id"]
            else:
                data["dashboardHandoff"] = True  # code changes get their own run on the dashboard
                context = history if len(history) > 1 else []
            if quoted:
                context = context + [{"type": "message", "text": quoted}]
            if context:
                data["context"] = context
            handle = (await _gql(token, DISPATCH, {"input": data}))["cloudAgentTaskDispatch"]
        except RailwayError as exc:
            # A refused session or agent is replaced once; an HTTP error may have started the task.
            if retry and (chat["agent_id"] or chat["session_id"]) and "Returned HTTP" not in str(exc):
                _set_chat(db, cid, agent_id=None, session_id=None)
                continue
            raise
        if not handle.get("dashboardRunUrl"):
            _set_chat(db, cid, agent_id=handle["cloudAgentId"], session_id=handle["sessionId"],
                      task_id=handle["taskId"], pending=[])
        return handle


async def _follow(app, status, token, cid, task_id, answered=()):
    """Poll a task until it finishes or needs the user, then show the result."""
    db = app.DB
    chat = _chat(db, cid)
    variables = {"cloudAgentId": chat["agent_id"], "sessionId": chat["session_id"], "taskId": task_id}
    started, failures, ticks, shown = time.monotonic(), 0, 0, ""
    while True:
        task, pending = None, []
        try:
            task = (await _gql(token, TASK, variables))["cloudAgentTask"]
            failures = 0
        except (aiohttp.ClientError, asyncio.TimeoutError, RailwayError):
            failures += 1
            if failures >= 5:
                raise
        if task:
            pending = [item for item in task.get("pendingInteractions") or []
                       if item["requestId"] not in answered]
            if task["status"] in FINISHED or (task["status"] == "AWAITING_INPUT" and pending):
                break
        elapsed = int(time.monotonic() - started)
        if elapsed > WAIT_LIMIT:
            return await _show(status, f"**֍ Still Working After {WAIT_LIMIT // 60} Minutes.** "
                                       f"Send {client.CMD}RwLast Later To Get The Answer.")
        ticks += 1
        if task and ticks % 3 == 0:
            tools = (task.get("progress") or {}).get("tools") or []
            text = f"{MARK} ֍ Working . . . {elapsed}s" + "".join(f"\n↳ {tool}" for tool in tools[-4:])
            if text != shown:
                shown = text
                try:
                    await status.edit(text, parse_mode="")
                except Exception:
                    pass
        await asyncio.sleep(POLL_SECONDS)

    if task["status"] == "AWAITING_INPUT":
        approvals = [item for item in pending if {"ALLOW", "APPROVE"} & set(item.get("actions") or [])]
        questions = [item.get("message") or item.get("tool") or "(No Description)" for item in pending]
        if approvals:
            answer = ("**֍ The Agent Wants Your Approval:**\n" + "\n".join(f"- {q}" for q in questions)
                      + f"\n\n{client.CMD}RwAllow Or {client.CMD}RwDeny")
        else:
            answer = "\n".join(questions)
        if task.get("text"):
            answer = task["text"] + "\n\n" + answer
        _set_chat(db, cid, pending=approvals, asked=[item["requestId"] for item in pending])
        rows = _history(db, cid)
        if not rows or rows[-1]["text"] != answer:  # RwLast may show the same question again
            _log(db, cid, "agent", answer)
        return await _show(status, answer)

    if task["status"] == "COMPLETED":
        role, answer = "agent", task.get("text") or "(No Response)"
    elif task.get("error") == "The task was cancelled":
        role, answer = "system", "**֍ Stopped.**"
    else:
        role, answer = "system", "**֍ The Agent Failed:** " + (task.get("error") or "No Reason Given")
    if _chat(db, cid).get("logged_task") != task_id:
        _log(db, cid, role, answer)
    failed = task["status"] == "FAILED"  # the next request starts a new agent with the history
    _set_chat(db, cid, logged_task=task_id, pending=[], asked=[], stale=failed)
    await _show(status, answer)


async def _ask(event, prompt, context=None):
    app, db = event.client, event.client.DB
    name, account = _active(db)
    if not account:
        return await _note(event, f"No Railway Account Yet: {client.CMD}RwLogin <token>", reply=True)
    if not account.get("env_id"):
        try:
            account = await _ensure_project(app, name)
        except Exception as exc:
            return await _note(event, "Railway: Could Not Prepare A Project: " + _why(exc), reply=True)
    cid = (_current_chat(db) or _new_chat(db))["id"]
    waiting = _lock(app, cid).locked()
    status = await _note(event, "Waiting For The Previous Answer . . ." if waiting else "Thinking . . .", reply=True)

    async def work():
        current = await _ensure_project(app, name)
        await _collect(db, cid)
        _bind(db, cid, name, current)
        chat = _chat(db, cid)
        if not chat["title"]:
            _set_chat(db, cid, title=" ".join(prompt.split())[:60])
        quoted = "".join(f"> {line}\n" for line in context.split("\n")) + "\n" if context else ""
        _log(db, cid, "user", quoted + prompt)
        answered = tuple(chat.get("asked") or ())
        try:
            handle = await _dispatch(current["token"], db, cid, prompt, context)
        except RailwayError:
            fresh = await _ensure_project(app, name, verify=True)
            if fresh["env_id"] == chat["env_id"]:
                raise
            _bind(db, cid, name, fresh)
            handle = await _dispatch(fresh["token"], db, cid, prompt, context)
        if handle.get("dashboardRunUrl"):
            answer = ("**֍ This Needs A Code Change, So Railway Runs It On The Agent Dashboard:**\n"
                      + handle["dashboardRunUrl"])
            _log(db, cid, "agent", answer)
            return await _show(status, answer)
        await _follow(app, status, current["token"], cid, handle["taskId"], answered)

    _spawn(_background(app, status, cid, work))


def _replied_text(event):
    reply = getattr(event, "reply_to_message", None)
    text = str((reply.text or reply.caption or "") if reply else "")
    return None if not text or text.startswith(MARK) else text[:6000]


# ---------------------------------------------------------------- accounts

def _envs(project):
    return [{"id": edge["node"]["id"], "name": edge["node"]["name"]}
            for edge in project["environments"]["edges"] if edge["node"].get("canAccess", True)]


async def _create_project(token):
    """Create the agent's project in the first workspace that accepts it."""
    error = RailwayError("This Account Has No Workspace To Create A Project In")
    for workspace in (await _gql(token, WORKSPACES))["me"]["workspaces"]:
        try:
            project = (await _gql(token, CREATE_PROJECT, {"input": {
                "name": PROJECT_NAME, "workspaceId": workspace["id"]}}))["projectCreate"]
        except RailwayError as exc:
            error = exc
            continue
        return {"id": project["id"], "name": project["name"],
                "workspace": workspace["name"], "envs": _envs(project)}
    raise error


async def _ensure_project(app, name, verify=False):
    """The account with a usable project, choosing or creating one when needed.

    ``verify`` also replaces a saved project that was deleted or is no longer accessible.
    """
    db = app.DB
    async with _LOCKS.setdefault((id(app), "project", name), asyncio.Lock()):
        account = _accounts(db)[name]
        if account.get("env_id") and not verify:
            return account
        projects = await _projects(account["token"])
        if any(env["id"] == account.get("env_id") for project in projects for env in project["envs"]):
            return account
        project = next((p for p in projects if p["name"] == PROJECT_NAME), None)
        if not project and len(projects) == 1:
            project = projects[0]
        if not project:
            try:
                project = await _create_project(account["token"])
            except RailwayError:
                if not projects:
                    raise
                project = projects[0]  # e.g. the plan allows no more projects
        _select(db, name, project)
        return _accounts(db)[name]


async def _projects(token):
    data = await _gql(token, PROJECTS)
    spaces = [(ws["name"], [edge["node"] for edge in ws["projects"]["edges"]])
              for ws in data["me"]["workspaces"]]
    spaces += [(ws["name"], ws.get("projects") or []) for ws in data.get("externalWorkspaces") or []]
    found, seen = [], set()
    for workspace, projects in spaces:
        for project in projects:
            if project.get("deletedAt") or project["id"] in seen:
                continue
            seen.add(project["id"])
            envs = _envs(project)
            if envs:
                found.append({"id": project["id"], "name": project["name"],
                              "workspace": workspace, "envs": envs})
    return found


def _select(db, name, project, env_name=None):
    wanted = (env_name or "production").strip().casefold()
    env = next((e for e in project["envs"] if e["name"].casefold() == wanted), None)
    if not env:
        if env_name:
            return None
        env = project["envs"][0]
    _set_account(db, name, project_id=project["id"], project=project["name"],
                 env_id=env["id"], env=env["name"])
    return env


@client.Command(command=r"RwLogin\s+(\S+)(?:\s+(\S+))?")
async def login(event):
    app, db, chat_id = event.client, event.client.DB, event.chat_id
    token = str(event.pattern_match.group(1))
    wanted = event.pattern_match.group(2)
    try:
        await event.delete()  # the message holds the token
    except Exception:
        pass
    status = await app.send_message(chat_id, f"**{MARK} ֍ Checking The Token . . .**")
    name_rule = r"[A-Za-z][A-Za-z0-9_-]{0,31}"
    if wanted and not re.fullmatch(name_rule, str(wanted)):
        return await status.edit(f"**{MARK} ֍ The Name Must Start With A Letter And Use Only Letters, Digits, - And _.**")
    try:
        me = (await _gql(token, ME))["me"]
        accounts = _accounts(db)
        if wanted:
            name = str(wanted)
        else:
            base = re.sub(r"[^A-Za-z0-9_-]", "", me["email"].split("@")[0])[:28]
            base = base if re.fullmatch(name_rule, base) else "account"
            name, number = base, 2
            while name in accounts and accounts[name].get("email") != me["email"]:
                name, number = f"{base}{number}", number + 1
        old = accounts.get(name, {})
        if old.get("email") != me["email"]:
            old = {}
        accounts[name] = {**old, "token": token, "email": me["email"]}
        db.set_key("RAILWAY_ACCOUNTS", accounts)
        db.set_key("RAILWAY_ACTIVE", {"name": name})
        text = f"Logged In As {me['email']} ( Account: {name} )."
        try:
            account = await _ensure_project(app, name, verify=True)
            text += f"\n\n֍ Project: {account['project']} · {account['env']}"
        except Exception as exc:
            text += f"\nNo Project Yet ({_why(exc)}). It Is Retried With Your Next Message."
        text += "\nThe Agent Uses Your Railway Agent Credits."
        await status.edit(_html(text), parse_mode="html")
    except Exception as exc:
        await status.edit(_html(f"Login Failed: {_why(exc)}\n"
                          "Use An Account Token (No Workspace Selected) From railway.com/account/tokens"),
                          parse_mode="html")


@client.Command(command="RwAccounts")
async def accounts_list(event):
    accounts = _accounts(event.client.DB)
    if not accounts:
        return await _note(event, f"No Accounts. Add One: {client.CMD}RwLogin <token>")
    active, _ = _active(event.client.DB)
    lines = ["**֍ Railway Accounts**"]
    for name, account in accounts.items():
        project = f"{account['project']} · {account['env']}" if account.get("env_id") else "No Project"
        lines.append(f"{'🟢' if name == active else '⚪'} {name} ({account['email']}): {project}")
    await _show(event, "\n".join(lines))


@client.Command(command=r"RwUse\s+(\S+)")
async def use(event):
    name = str(event.pattern_match.group(1))
    if name not in _accounts(event.client.DB):
        return await _note(event, f"No Account Called {name}.")
    event.client.DB.set_key("RAILWAY_ACTIVE", {"name": name})
    await _note(event, f"Active Account: {name}")


@client.Command(command=r"RwLogout\s+(\S+)")
async def logout(event):
    db, name = event.client.DB, str(event.pattern_match.group(1))
    accounts = _accounts(db)
    if accounts.pop(name, None) is None:
        return await _note(event, f"No Account Called {name}.")
    db.set_key("RAILWAY_ACCOUNTS", accounts)
    if (db.get_key("RAILWAY_ACTIVE") or {}).get("name") == name:
        db.set_key("RAILWAY_ACTIVE", {"name": next(iter(accounts), None)})
    await _note(event, f"Removed {name}. Its Chat History Is Kept.")


@client.Command(command="RwProjects")
async def projects_list(event):
    db = event.client.DB
    name, account = _active(db)
    if not account:
        return await _note(event, f"No Railway Account Yet: {client.CMD}RwLogin <token>")
    await _note(event, "Loading The Projects . . .")
    try:
        projects = await _projects(account["token"])
    except Exception as exc:
        return await _note(event, "Railway: " + _why(exc))
    if not projects:
        return await _note(event, "This Account Has No Projects Yet. One Is Created With Your Next Message.")
    _set_account(db, name, listing=projects)
    lines = ["**֍ Projects**"]
    for number, project in enumerate(projects, 1):
        envs = ", ".join(env["name"] for env in project["envs"])
        current = " 🟢" if project["id"] == account.get("project_id") else ""
        lines.append(f"{number}. {project['name']} ({project['workspace']}) · {envs}{current}")
    lines.append(f"\n֍ Choose: {client.CMD}RwProject <Number> [Environment]")
    await _show(event, "\n".join(lines))


@client.Command(command=r"RwProject\s+(\d+)(?:\s+(.+))?")
async def project_select(event):
    db = event.client.DB
    name, account = _active(db)
    number = int(event.pattern_match.group(1))
    listing = (account or {}).get("listing") or []
    if not 1 <= number <= len(listing):
        return await _note(event, f"Run {client.CMD}RwProjects And Pick A Number From The List.")
    project = listing[number - 1]
    wanted = event.pattern_match.group(2)
    env = _select(db, name, project, str(wanted) if wanted else None)
    if not env:
        return await _note(event, "That Environment Is Not In This Project.")
    await _note(event, f"✅ Project: {project['name']} · {env['name']}")


# ---------------------------------------------------------------- conversations

@client.Command(command=r"Rw(?:\s+([\s\S]+))?")
async def ask(event):
    given = event.pattern_match.group(1)
    context = _replied_text(event)
    prompt = str(given).strip() if given else ""
    if not prompt and context:
        prompt, context = context, None
    if not prompt:
        return await _note(event, f"Usage: {client.CMD}Rw <Your Question>")
    await _ask(event, prompt, context)


@client.Command(command=r"RwChat\s+(on|off)")
async def chat_mode(event):
    db = event.client.DB
    chats = db.get_key("RAILWAY_MODE") or []
    enable = str(event.pattern_match.group(1)).lower() == "on"
    chats = [chat for chat in chats if chat != event.chat_id] + ([event.chat_id] if enable else [])
    db.set_key("RAILWAY_MODE", chats)
    if not enable:
        return await _note(event, "Chat Mode Is Off Here.")
    await _note(event, "Chat Mode Is On: Every Message You Write Here Goes To The Railway Agent, "
                       "And Everyone In This Chat Can See Its Answers.")


@client.Command(allowedits=False)
async def chat_message(event):
    if event.chat_id not in (event.client.DB.get_key("RAILWAY_MODE") or []):
        return
    text = str(event.text or event.caption or "").strip()
    if not text or text.startswith((client.CMD, MARK)):
        return
    if getattr(event, "forward_origin", None) or getattr(event, "forward_date", None):
        return
    await _ask(event, text, _replied_text(event))


@client.Command(command=r"RwNew(?:\s+(clean))?")
async def new_chat(event):
    db = event.client.DB
    previous = _current_chat(db)
    clean = bool(event.pattern_match.group(1))
    parent = None
    if previous and not clean:
        # An empty conversation has nothing to pass on, so link to what it was linked to.
        parent = previous["id"] if _history(db, previous["id"]) else previous.get("parent")
    chat = _new_chat(db, parent)
    memory = " It Remembers The Earlier Work." if parent else ""
    await _note(event, f"🆕 Conversation #{chat['id']} Started.{memory}")


@client.Command(command="RwChats")
async def chats_list(event):
    db = event.client.DB
    chats = _chats(db)
    if not chats:
        return await _note(event, "No Saved Conversations.")
    lines = ["**֍ Conversations**"]
    for chat in chats:
        current = " 🟢" if chat["id"] == db.get_key("RAILWAY_CHAT") else ""
        where = f" · {chat['account']}: {chat['project']}/{chat['env']}" if chat["account"] else ""
        lines.append(f"{chat['id']}. {chat['title'] or '(Empty)'}{where} "
                     f"· {len(_history(db, chat['id']))} Messages{current}")
    lines.append(f"\n֍ Continue: {client.CMD}RwOpen <Number>")
    await _show(event, "\n".join(lines))


@client.Command(command=r"RwOpen\s+(\d+)")
async def open_chat(event):
    db = event.client.DB
    _chats(db)
    chat = _chat(db, int(event.pattern_match.group(1)))
    if not chat:
        return await _note(event, "No Such Conversation.")
    db.set_key("RAILWAY_CHAT", chat["id"])
    name, _ = _active(db)
    if name and chat["account"] == name:
        _set_account(db, name, project_id=chat["project_id"], project=chat["project"],
                     env_id=chat["env_id"], env=chat["env"])
    await _note(event, f"Continuing #{chat['id']}: {chat['title'] or '(Empty)'}")


def _current(db):
    """The current conversation and the account that owns its running request."""
    chat = _current_chat(db)
    return (_accounts(db).get(chat["account"]) if chat else None), chat


async def _decide(event, allow):
    app, db = event.client, event.client.DB
    account, chat = _current(db)
    pending = (chat or {}).get("pending") or []
    if not account or not pending:
        return await _note(event, "Nothing Is Waiting For Approval.")
    cid, task_id = chat["id"], chat["task_id"]
    _set_chat(db, cid, pending=[])
    status = await _note(event, "Approved, Continuing . . ." if allow else "Rejected, Continuing . . .")
    status = status or event

    async def work():
        for item in pending:
            actions = item.get("actions") or []
            if allow:
                action = "ALLOW" if "ALLOW" in actions else "APPROVE"
            else:
                action = "DENY" if "DENY" in actions else "DECLINE"
            await _gql(account["token"], RESPOND, {"input": {
                "taskId": task_id, "requestId": item["requestId"], "action": action}})
            _log(db, cid, "system", ("Approved: " if allow else "Rejected: ")
                 + str(item.get("message") or item.get("tool") or item["requestId"]))
        await _follow(app, status, account["token"], cid, task_id,
                      tuple(item["requestId"] for item in pending))

    _spawn(_background(app, status, cid, work))


@client.Command(command="RwAllow")
async def allow_action(event):
    await _decide(event, True)


@client.Command(command="RwDeny")
async def deny_action(event):
    await _decide(event, False)


@client.Command(command="RwStop")
async def stop(event):
    account, chat = _current(event.client.DB)
    if not account or not chat.get("task_id"):
        return await _note(event, "Nothing To Stop.")
    try:
        await _gql(account["token"], CANCEL, {"taskId": chat["task_id"]})
    except Exception as exc:
        return await _note(event, "Railway: " + _why(exc))
    await _note(event, "⏹ Stop Requested.")


@client.Command(command="RwLast")
async def last(event):
    app = event.client
    account, chat = _current(app.DB)
    if not account or not chat.get("task_id"):
        return await _note(event, "No Request In This Conversation Yet.")
    status = await _note(event, "Getting The Answer . . .")
    status = status or event

    async def work():
        await _follow(app, status, account["token"], chat["id"], chat["task_id"])

    _spawn(_background(app, status, chat["id"], work))


# ---------------------------------------------------------------- HTML export

PAGE_STYLE = """
:root{--bg:#0b0a12;--card:#161426;--line:#2b2745;--text:#ece9fb;--muted:#9d97bd;--code:#0c0b16;--accent:#a78bfa}
:root[data-theme=light]{--bg:#f5f3ff;--card:#fff;--line:#e4defc;--text:#211c3a;--muted:#6f6990;--code:#f1eefc;--accent:#6d28d9}
*{box-sizing:border-box}
body{margin:0;color:var(--text);font:15px/1.75 Vazirmatn,Inter,"Segoe UI",Tahoma,sans-serif;background:var(--bg);
 background-image:radial-gradient(900px 500px at 15% -10%,#7c3aed38,transparent),radial-gradient(800px 500px at 100% 0,#db277726,transparent);background-attachment:fixed}
main{max-width:860px;margin:0 auto;padding:28px 16px 60px}
header{padding:24px;border-radius:22px;color:#fff;background:linear-gradient(135deg,#4c1d95,#7c3aed 55%,#db2777);box-shadow:0 18px 50px #4c1d9555}
header h1{margin:0;font-size:24px}header p{margin:6px 0 0;opacity:.88}
.bar{position:sticky;top:0;z-index:2;display:flex;gap:8px;padding:12px 0;backdrop-filter:blur(10px)}
.bar input,.bar button{font:inherit;color:var(--text);background:var(--card);border:1px solid var(--line);border-radius:12px;padding:8px 14px}
.bar input{flex:1;min-width:0}.bar button{cursor:pointer}
nav{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:8px}
nav a{color:var(--accent);text-decoration:none;border:1px solid var(--line);border-radius:999px;padding:3px 12px;background:var(--card)}
h2{margin:30px 0 12px;font-size:17px}h2 small{color:var(--muted);font-weight:400;margin:0 8px}
.msg{display:flex;flex-direction:column;align-items:flex-start;margin:14px 0}
.msg[hidden]{display:none}
.msg .who{font-size:12px;color:var(--muted);margin:0 8px 4px}
.bubble{max-width:88%;min-width:0;padding:12px 16px;border-radius:18px;border-top-left-radius:5px;background:var(--card);border:1px solid var(--line);overflow-wrap:anywhere}
.user{align-items:flex-end}
.user .bubble{color:#fff;border:0;border-radius:18px;border-top-right-radius:5px;background:linear-gradient(135deg,#7c3aed,#c026d3)}
.system{align-items:center}
.system .bubble{font-size:13px;color:var(--muted);border-style:dashed;border-radius:999px}
.line{white-space:pre-wrap}.gap{height:10px}
h3{margin:8px 0 4px;font-size:16px}
a{color:var(--accent)}.user a{color:#fff}
code{font-family:"JetBrains Mono",Consolas,monospace;font-size:13px;background:#8b5cf62b;padding:1px 5px;border-radius:6px}
pre{position:relative;background:var(--code);color:var(--text);border:1px solid var(--line);border-radius:12px;padding:34px 14px 12px;overflow-x:auto;text-align:left}
pre code{background:none;padding:0}
.copy{position:absolute;top:6px;right:8px;font-size:11px;color:var(--muted);background:none;border:1px solid var(--line);border-radius:8px;cursor:pointer}
footer{margin-top:36px;text-align:center;color:var(--muted);font-size:12px}
"""

PAGE_SCRIPT = """
document.querySelectorAll('time').forEach(t=>t.textContent=new Date(t.dataset.ts*1000).toLocaleString());
document.getElementById('theme').onclick=()=>{const r=document.documentElement;r.dataset.theme=r.dataset.theme==='light'?'dark':'light'};
document.getElementById('search').oninput=e=>{const q=e.target.value.toLowerCase();
document.querySelectorAll('.msg').forEach(m=>m.hidden=!m.textContent.toLowerCase().includes(q))};
document.querySelectorAll('pre').forEach(p=>{const b=document.createElement('button');b.textContent='Copy';b.className='copy';
b.onclick=()=>navigator.clipboard.writeText(p.querySelector('code').textContent).then(()=>b.textContent='Copied');p.appendChild(b)});
"""

_WHO = {"user": "You", "agent": "Railway Agent", "system": "System"}


def _page(name, conversations):
    """``conversations`` is a list of (chat, messages)."""
    total = sum(len(rows) for _, rows in conversations)
    index, body = [], []
    for chat, rows in conversations:
        title = html.escape(chat["title"] or "(Empty)")
        index.append(f'<a href="#c{chat["id"]}" dir="auto">#{chat["id"]} {title}</a>')
        body.append(f'<h2 id="c{chat["id"]}" dir="auto">{title}'
                    f'<small>{html.escape(chat["project"])} · {html.escape(chat["env"])}</small></h2>')
        for row in rows:
            role = row["role"] if row["role"] in _WHO else "system"
            body.append(f'<div class="msg {role}"><div class="who">{_WHO[role]} · '
                        f'<time data-ts="{int(row["ts"])}"></time></div>'
                        f'<div class="bubble">{_markup(row["text"], web=True)}</div></div>')
    nav = f'<nav>{"".join(index)}</nav>' if len(conversations) > 1 else ""
    return ('<!doctype html><html data-theme="dark"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Railway Chat · {html.escape(name)}</title><style>{PAGE_STYLE}</style></head><body><main>'
            f'<header><h1>🚆 Railway Agent</h1><p>Account: {html.escape(name)} · '
            f'{len(conversations)} Conversations · {total} Messages</p></header>'
            '<div class="bar"><input id="search" type="search" placeholder="Search Messages…" dir="auto">'
            f'<button id="theme" type="button">🌓</button></div>{nav}{"".join(body)}'
            f'<footer>Exported by TNTSelf</footer></main><script>{PAGE_SCRIPT}</script></body></html>')


@client.Command(command=r"RwExport(?:\s+(all))?")
async def export(event):
    app, db = event.client, event.client.DB
    chat = _current_chat(db)
    name = _active(db)[0] or "history"
    everything = bool(event.pattern_match.group(1))
    chats = _chats(db) if everything else ([chat] if chat else [])
    conversations = [(item, _history(db, item["id"])) for item in chats]
    conversations = [pair for pair in conversations if pair[1]]
    if not conversations:
        return await _note(event, "There Is No History To Export." if everything
                           else f"This Conversation Is Empty. Try {client.CMD}RwExport All")
    os.makedirs(app.PATH, exist_ok=True)
    path = os.path.join(app.PATH, f"Railway-Chat-{name}-{int(time.time())}.html")
    try:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(_page(name, conversations))
        await app.send_file(event.chat_id, path, caption=f"**{MARK} ֍ Railway Chat History ( {name} )**")
        await event.delete()
    except Exception as exc:
        await _note(event, "Export Failed: " + _why(exc))
    finally:
        if os.path.exists(path):
            os.remove(path)
