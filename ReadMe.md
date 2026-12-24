<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:ff512f,100:dd2476&height=220&section=header&text=TNT%20Self&fontSize=72&fontColor=ffffff&fontAlignY=38&desc=Telegram%20Userbot%20And%20Account%20Manager&descSize=20&descAlignY=60" alt="TNT Self" width="100%">
</p>

<p align="center">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&size=20&duration=2800&pause=900&color=DD2476&center=true&vCenter=true&width=600&lines=250%2B+plugins+in+one+self+bot;AI+secretary%2C+summaries+and+reply+ideas;Voice+chat+player+with+video;Group+games+with+coins+and+leaderboards" alt="Highlights">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-2.0.0-dd2476?style=for-the-badge" alt="Version 2.0.0">
  <img src="https://img.shields.io/badge/python-3.15-3776ab?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.15">
  <img src="https://img.shields.io/badge/Kurigram-MTProto-26a5e4?style=for-the-badge&logo=telegram&logoColor=white" alt="Kurigram">
  <img src="https://img.shields.io/badge/uvloop-enabled-8a2be2?style=for-the-badge" alt="uvloop">
  <img src="https://img.shields.io/badge/Docker-ready-2496ed?style=for-the-badge&logo=docker&logoColor=white" alt="Docker">
</p>

<p align="center">
  <img src="https://img.shields.io/github/last-commit/iMaBoLi/TNTSelf?style=flat-square&color=dd2476" alt="Last commit">
  <img src="https://img.shields.io/github/commit-activity/m/iMaBoLi/TNTSelf?style=flat-square&color=ff512f" alt="Commit activity">
  <img src="https://img.shields.io/github/repo-size/iMaBoLi/TNTSelf?style=flat-square&color=8a2be2" alt="Repository size">
  <img src="https://img.shields.io/github/stars/iMaBoLi/TNTSelf?style=flat-square&color=f5c542" alt="Stars">
</p>

<p align="center">
  <img src="https://skillicons.dev/icons?i=py,docker,postgres,sqlite,github" alt="Python, Docker, PostgreSQL, SQLite, GitHub">
</p>

<p align="center">
  <a href="#persian">فارسی</a> ·
  <a href="#in-action">In Action</a> ·
  <a href="#whats-new-in-200">What's New</a> ·
  <a href="#features">Features</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="#configuration">Configuration</a> ·
  <a href="#how-it-works">How It Works</a> ·
  <a href="#write-a-plugin">Write A Plugin</a> ·
  <a href="#faq">FAQ</a> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

---

## Overview

**TNT Self** turns your Telegram account into a toolbox. A **manager bot** installs and manages sessions, and the **userbot** runs on your own account, where every feature is one dot command away.

| 250+ | 860+ | 23 | 20+ |
|:---:|:---:|:---:|:---:|
| plugins | command handlers | group games | AI providers and models |

```text
.Help              browse every plugin by category
.Help search <word>   find a command
.Panel             control panel with 17 themes
.Ping              check the response time
```

## In Action

Type a command in any chat and the message turns into the answer.

```text
You   .Alert Dollar 120000
Self  ֍ Alert #1 Added: US Dollar > 120,000 T

You   .SecretaryInfo I Am Back At 6 PM
Self  ֍ Secretary Info Is Set.

You   .MirrorAdd @somechannel
Self  ֍ Route #1 Added: Some Channel → My Channel
```

<details>
<summary><b>Command cheat sheet</b></summary>

| Area | Commands |
|---|---|
| Help and settings | `.Help` `.Panel` `.Ping` `.Info` |
| AI | `.AiHelp` `.Summary` `.Suggest` `.Pick` `.Rewrite` `.Do` |
| Automation | `.Secretary` `.AntiDelete` `.Watch` `.MirrorAdd` `.Alert` `.Capsule` `.Remind` |
| Media | `.Play` `.Music` `.YtDown` `.Q` `.Ocr` `.ToText` `.Sub` `.Dub` |
| Groups | `.Guard` `.GuardLink` `.Warn` |
| Games | `.GMHokm` `.GMMafia` `.GMChess` `.Coins` `.Daily` `.CoinTop` |
| Money | `.Expense` `.Income` `.Budget` `.Debts` `.Dong` |

</details>

## What's New In 2.0.0

| Feature | What it does | Start with |
|---|---|---|
| **AI Secretary** | Answers private messages in your style while you are away | `.Secretary On` |
| **Anti Delete** | Copies deleted private messages to Saved Messages | `.AntiDelete On` |
| **Channel Mirror** | Reposts channels into yours with filters and translation | `.MirrorAdd @channel` |
| **Price Alert** | Tells you when dollar, gold or crypto reaches your price | `.Alert Dollar 120000` |
| **Time Capsule** | Delivers a message at a later date | `.Capsule <Time> <Text>` |
| **Reply Suggestions** | Three ready replies to pick from | `.Suggest` |
| **Word Watch** | Alerts you when a keyword appears in your chats | `.Watch <Word>` |
| **Wrapped** | An image card of your week, month or year | `.Wrapped` |
| **Coins** | Daily reward, bets, badges and leaderboards in games | `.Daily` |
| **Voice Chat** | Plays music and video in group calls | `.Play <query>` |
| **Quote Sticker** | Turns messages into stickers in any script | `.Q` |
| **Do Assistant** | Plain language to command, run after you confirm | `.Do <request>` |

Under the hood: **Python 3.15**, the whole project now runs on **uvloop**, blocking work stays off the event loop, FloodWait is waited out automatically, and every message follows one text theme. The full list is in the [changelog](CHANGELOG.md).

## Features

<details open>
<summary><b>AI</b></summary>

- 20+ providers and models for chat, image, vision and speech, including Gemini, Groq, OpenRouter, Mistral, Cohere, NVIDIA, Cloudflare, OVHcloud and Pollinations.
- Shared chat history with `.AiChats`, `.AiOpen` and `.AiExport`.
- Chat summaries (`.Summary 100`), reply suggestions and tone rewriting.

</details>

<details>
<summary><b>Games</b></summary>

- 23 games, including Hokm, Mafia (5 to 12 players), Chess, Battleship, Trivia, Esm Famil and Word Guess.
- Coins, bets, daily reward, shop, badges and `.CoinTop`.

</details>

<details>
<summary><b>Media And Downloads</b></summary>

- YouTube, Instagram, TikTok, X, SoundCloud, Aparat, Spotify, Pinterest and GitHub.
- Music search with tagged MP3 downloads, voice chat player, wallpapers.
- Speech to text, voice translation, auto subtitles and dubbing.
- Photo and video conversion, collage, OCR, QR code, PDF to image.

</details>

<details>
<summary><b>Groups And Private Chats</b></summary>

- Group Guard with captcha, link lock and warnings.
- Ban, kick, mute, welcome, statistics, auto join and leave.
- Private message lock, anti spam, filters, secretary and anti delete.

</details>

<details>
<summary><b>Tools And Everyday</b></summary>

- Notes, todo, reminders, ledger with budgets and debts, birthdays, prayer times.
- Calculator, unit converter, encoders, network and URL tools.
- Profile tools, clock in name and bio, quick replies, auto actions.

</details>

## How It Works

### The big picture

```mermaid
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

## Quick Start

### Docker

```bash
git clone https://github.com/iMaBoLi/TNTSelf.git
cd TNTSelf
cp .env.example .env      # fill in the values below
docker build -t tntself .
docker run -d --name tntself --env-file .env -v tntself-data:/data tntself
```

### Local

```bash
python3.15 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env           # load it into your shell before starting
python -m TNTSelf
```

FFmpeg, Chromium, Tesseract and fonts are needed for the media plugins; the [Dockerfile](Dockerfile) lists them all. uvloop is skipped on Windows.

### Cloud (Railway Or Any Docker Host)

1. Add a PostgreSQL database and set `DATABASE_URL`.
2. Deploy this repository with its Dockerfile.
3. Mount a persistent volume at `/data`.
4. Set the Telegram variables. It is a background worker, so no web domain is needed.

## Write A Plugin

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

## Configuration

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

## First Run

1. Open your manager bot and send `/start`.
2. Share your own phone number with the contact button.
3. Choose **Install Self**, then log in with your phone number (code and two step password) or import a StringSession.
4. Send `.Help` from your account.

Installing needs an active subscription, or an ID listed in `ADMINS`.

Manager bot commands: `/panel` (admin console), `/user [id]`, `/setting`, `/reload`, `/id`.

## FAQ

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

## Security And Privacy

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

## Versioning

The release number lives in [`VERSION`](VERSION). Release notes are in [`CHANGELOG.md`](CHANGELOG.md).

<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:dd2476,100:ff512f&height=110&section=footer" alt="" width="100%">
</p>
