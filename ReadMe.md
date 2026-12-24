<div align="center">

<img src="https://capsule-render.vercel.app/api?type=venom&color=0:00f5a0,100:00d9f5&height=240&section=header&text=TNT%20SELF&fontSize=80&fontColor=00d9f5&stroke=00f5a0&strokeWidth=1&animation=twinkling&desc=one%20dot%20command%20away&descSize=20&descAlignY=72" alt="TNT Self" width="100%">

<img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=600&size=22&duration=2200&pause=700&color=00D9F5&center=true&vCenter=true&width=640&lines=%3E+.Secretary+On;%3E+.Summary+100;%3E+.Play+your+song;%3E+.Alert+Dollar+120000;%3E+.GMMafia" alt="Command examples">

![version](https://img.shields.io/badge/version-2.0.1-00d9f5?style=flat-square&labelColor=0d1117)
![python](https://img.shields.io/badge/python-3.11-00f5a0?style=flat-square&labelColor=0d1117&logo=python&logoColor=white)
![kurigram](https://img.shields.io/badge/kurigram-MTProto-00d9f5?style=flat-square&labelColor=0d1117&logo=telegram&logoColor=white)
![uvloop](https://img.shields.io/badge/uvloop-on-00f5a0?style=flat-square&labelColor=0d1117)
![docker](https://img.shields.io/badge/docker-ready-00d9f5?style=flat-square&labelColor=0d1117&logo=docker&logoColor=white)

**[ Start ](#boot-sequence)** &nbsp;/&nbsp; **[ Powers ](#powers)** &nbsp;/&nbsp; **[ Commands ](#command-deck)** &nbsp;/&nbsp; **[ Config ](#control-room)** &nbsp;/&nbsp; **[ فارسی ](#persian)** &nbsp;/&nbsp; **[ Changelog ](CHANGELOG.md)**

</div>

```console
tnt@self:~$ whoami
A Telegram userbot with a manager bot that installs and runs your sessions.

tnt@self:~$ stats
plugins ........... 250+
command handlers .. 860+
group games ....... 23
AI models ......... 20+
panel themes ...... 17
```

## Powers

<table>
<tr>
<td width="50%" valign="top">

### `AI`
Chat, image, vision and speech through Gemini, Groq, OpenRouter, Mistral, Cohere, NVIDIA, Cloudflare and more.

`.Summary` `.Suggest` `.Rewrite` `.Do`

</td>
<td width="50%" valign="top">

### `Autopilot`
A secretary that answers in your style, deleted message recovery, channel mirroring and price alerts.

`.Secretary` `.AntiDelete` `.MirrorAdd` `.Alert`

</td>
</tr>
<tr>
<td width="50%" valign="top">

### `Media`
YouTube, Instagram, TikTok, Spotify and more. Voice chat player, subtitles, dubbing, OCR, quote stickers.

`.YtDown` `.Play` `.Sub` `.Q`

</td>
<td width="50%" valign="top">

### `Games`
Hokm, Mafia, Chess, Battleship, Trivia, Esm Famil. Coins, bets, shop, badges and leaderboards.

`.GMHokm` `.GMMafia` `.Daily` `.CoinTop`

</td>
</tr>
<tr>
<td width="50%" valign="top">

### `Groups`
Captcha guard, link lock, warnings, ban and mute, welcome messages, private chat lock and anti spam.

`.Guard` `.GuardLink` `.Warn`

</td>
<td width="50%" valign="top">

### `Daily Life`
Notes, reminders, ledger with budgets and debts, birthdays, prayer times, converters and network tools.

`.Remind` `.Expense` `.Budget` `.Dong`

</td>
</tr>
</table>

## Command Deck

```text
You   .Alert Dollar 120000
Self  ֍ Alert #1 Added: US Dollar > 120,000 T

You   .SecretaryInfo I Am Back At 6 PM
Self  ֍ Secretary Info Is Set.

You   .MirrorAdd @somechannel
Self  ֍ Route #1 Added: Some Channel → My Channel
```

| Type this | To get |
|---|---|
| `.Help` | Every plugin, by category |
| `.Help search <word>` | A command you half remember |
| `.Panel` | The control panel |
| `.Ping` | Response time |
| `.Watch <Word>` | An alert when a keyword appears |
| `.Capsule <Time> <Text>` | A message delivered later |
| `.Wrapped` | An image card of your week, month or year |

## Boot Sequence

> **`01`** &nbsp; Clone and configure

```bash
git clone https://github.com/iMaBoLi/TNTSelf.git
cd TNTSelf
cp .env.example .env
```

> **`02`** &nbsp; Launch with Docker

```bash
docker build -t tntself .
docker run -d --name tntself --env-file .env -v tntself-data:/data tntself
```

> **`03`** &nbsp; Install your self

Send `/start` to your manager bot, share your own number with the contact button, choose **Install Self**, then log in (code and two step password) or import a StringSession. Installing needs an active subscription, or an ID listed in `ADMINS`.

> **`04`** &nbsp; Say hello

Send `.Help` from your account.

<details>
<summary><b>Run without Docker</b></summary>

```bash
python3.11 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env           # load it into your shell before starting
python -m TNTSelf
```

FFmpeg, Chromium, Tesseract and fonts are needed for the media plugins; the [Dockerfile](Dockerfile) lists them all. uvloop is skipped on Windows.

</details>

<details>
<summary><b>Deploy to Railway or any Docker host</b></summary>

1. Add a PostgreSQL database and set `DATABASE_URL`.
2. Deploy this repository with its Dockerfile.
3. Mount a persistent volume at `/data`.
4. Set the Telegram variables. It is a background worker, so no web domain is needed.

</details>

## Under The Hood

### The big picture

```mermaid
%%{init: {"theme": "dark"}}%%
flowchart LR
    You([You]) -->|"/start"| Bot[Manager Bot]
    Bot -->|phone, code, 2FA| Session[(Session)]
    Session --> DB[(PostgreSQL or SQLite)]
    DB --> Self[Userbot On Your Account]
    You -->|".Command"| Self
    Self --> Plugins[[Plugins]]
    Plugins --> Telegram((Telegram))
    Plugins --> Services((AI, Media And Market APIs))
```

A plugin that fails to load is skipped and reported to the log group, and the rest keep running.

### One secretary reply

```mermaid
%%{init: {"theme": "dark"}}%%
sequenceDiagram
    participant P as Someone
    participant S as Your Self
    participant A as AI Service
    P->>S: Private message
    S->>S: Wait (30 seconds by default)
    alt You answered first, or you are online
        S-->>S: Stay silent
    else You are away
        S->>A: Message, your style and notes
        A-->>S: Reply
        S->>P: Reply marked with a robot sign
        S->>S: Copy to Saved Messages
    end
```

## Build Your Own Plugin

Create `TNTSelf/plugins/Hello.py`:

```python
from TNTSelf import client

__NAME__ = "Hello"
client.HELP.update({__NAME__: {
    "Help": "Say Hello.",
    "Commands": {"{CMD}Hello <Name>": {"Help": "To Greet Someone."}},
}})


@client.Command(command=r"Hello\s+(.+)")
async def hello(event):
    await event.edit(f"**֍ Hello** `{event.pattern_match.group(1)}`")
```

Then add `"Hello"` to `TNTSelf/migrated.py` so it loads, and to `CATEGORY_SEEDS` in `TNTSelf/plugins/MainHelp.py` so it shows in `.Help`.

```text
TNTSelf/
├── bot/          manager bot (install, panel, admin)
├── events/       command decorator
├── functions/    shared helpers (AI, database, economy, markets)
├── plugins/      userbot features
│   ├── ai/       AI providers
│   └── games/    group games
└── migrated.py   list of plugins to load
```

## Control Room

| Variable | Required | Description |
|---|:---:|---|
| `API_ID` | Yes | From [my.telegram.org](https://my.telegram.org) |
| `API_HASH` | Yes | From [my.telegram.org](https://my.telegram.org) |
| `BOT_TOKEN` | Yes | Manager bot token from @BotFather, or use `BOT_SESSION` |
| `ADMINS` | **Set it** | Comma separated administrator IDs |
| `DATABASE_URL` | Production | PostgreSQL URL; SQLite is used without it |
| `DB_SSLMODE` | No | PostgreSQL SSL mode, default `require` |
| `LOG_GROUP_ID` | Recommended | Group for startup and runtime errors |
| `REALM` | **Set it** | Startup and log chat ID |
| `BACKFILES` | **Set it** | Destination for redacted database backups |
| `CHANNELS` | No | Required subscription channels |
| `SESSIONS_JSON` | No | Initial user sessions as a JSON object |
| `MAINPATH` | No | Download path; `/data/downloads/` in Docker |
| `MAX_SIZE` | No | Largest media size in bytes |
| `FLOOD_SLEEP_THRESHOLD` | No | Longest FloodWait to wait out, default 120 seconds |

> [!IMPORTANT]
> `ADMINS`, `REALM`, `BACKFILES` and `CHANNELS` have built in defaults that belong to the original author. Set your own values before running your copy.

Some plugins need their own API keys and ask for them through their commands.

Manager bot commands: `/panel` (admin console), `/user [id]`, `/setting`, `/reload`, `/id`.

## Troubleshooting

<details>
<summary><b>A command does nothing</b></summary>

Check that it starts with a dot and that you are the sender. `.Ping` tells you if the userbot is running, and load failures are reported to the log group.

</details>

<details>
<summary><b>How do I update?</b></summary>

Pull the latest code and rebuild the image, because a restart alone does not install new packages or a new Python version.

```bash
git pull
docker build -t tntself .
docker rm -f tntself
docker run -d --name tntself --env-file .env -v tntself-data:/data tntself
```

</details>

<details>
<summary><b>Where is my data?</b></summary>

In PostgreSQL when `DATABASE_URL` is set, otherwise in SQLite. Downloads go to `MAINPATH`. Keep the database and the `/data` volume between deployments.

</details>

## Safety First

> [!WARNING]
> A session string gives full access to a Telegram account. Never share it, your login code or your 2FA password. Keep the manager bot private and check the admin IDs.

> [!NOTE]
> AI features such as the Secretary, Summary and Suggest send message text to external AI services. Anti Delete keeps only messages received while it is on, and its cache is cleared on restart.

Userbots are subject to Telegram's terms. Automating an account too aggressively can get it limited; use it responsibly.

<a id="persian"></a>

## فارسی

<div dir="rtl">

**TNT Self** سلف‌بات تلگرام با بیش از ۲۵۰ پلاگین است. ربات مدیر اکانت را نصب می‌کند و بعد همهٔ قابلیت‌ها با یک دستور نقطه‌دار روی اکانت خودتان اجرا می‌شوند.

- راهنمای همهٔ دستورها: `.Help`
- منشی هوشمند در پیوی: `.Secretary On`
- نگه داشتن پیام‌های پاک‌شده: `.AntiDelete On`
- آینه کردن کانال: `.MirrorAdd`
- هشدار قیمت دلار و طلا و ارز دیجیتال: `.Alert`
- بازی گروهی با سکه و جدول برترین‌ها: `.GMHokm` و `.CoinTop`

برای نصب، `.env` را پر کنید و با Docker اجرا کنید. بخش [Quick Start](#quick-start) همهٔ مراحل را دارد.

</div>

---

<div align="center">

Version in [`VERSION`](VERSION) &nbsp;/&nbsp; Notes in [`CHANGELOG.md`](CHANGELOG.md) &nbsp;/&nbsp; Working rules in [`RULES.md`](RULES.md)

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:00f5a0,100:00d9f5&height=4" alt="" width="100%">

</div>
