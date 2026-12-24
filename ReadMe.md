<div align="center">

<img src="assets/hero.svg" alt="TNT Self" width="100%">

![version](https://img.shields.io/badge/version-3.0.0-22d3ee?style=flat-square&labelColor=0b0f1a) ![python](https://img.shields.io/badge/python-3.11-34d399?style=flat-square&labelColor=0b0f1a) ![docker](https://img.shields.io/badge/docker-ready-f472b6?style=flat-square&labelColor=0b0f1a)

**[Powers](#powers)** · **[Commands](#command-deck)** · **[Start](#boot-sequence)** · **[Config](#control-room)** · **[فارسی](#persian)** · **[Changelog](CHANGELOG.md)**

</div>

A Telegram userbot with a manager bot that installs and runs your sessions. Every feature is one dot command away.

<p align="center"><img src="assets/stats.svg" alt="250+ plugins, 860+ command handlers, 23 group games, 20+ AI models" width="100%"></p>
## Powers

<p align="center"><img src="assets/powers.svg" alt="AI, Autopilot, Media, Games, Groups, Daily Life" width="100%"></p>

<details>
<summary><b>Everything inside</b></summary>

- **AI:** Gemini, Groq, OpenRouter, Mistral, Cohere, NVIDIA, Cloudflare and more. `.Summary` `.Suggest` `.Rewrite` `.Do`
- **Autopilot:** `.Secretary` `.AntiDelete` `.MirrorAdd` `.Alert`
- **Media:** YouTube, Instagram, TikTok, Spotify and more, voice chat player, subtitles, dubbing, OCR, quote stickers. `.YtDown` `.Play` `.Sub` `.Q`
- **Games:** Hokm, Mafia, Chess, Battleship, Trivia, Esm Famil, coins and leaderboards. `.GMHokm` `.GMMafia` `.Daily` `.CoinTop`
- **Groups:** captcha guard, link lock, warnings, ban and mute, welcome, anti spam. `.Guard` `.GuardLink` `.Warn`
- **Daily life:** notes, reminders, ledger, budgets, birthdays, prayer times. `.Remind` `.Expense` `.Budget` `.Dong`

</details>

## Command Deck

<p align="center"><img src="assets/deck.svg" alt="Example commands and replies" width="100%"></p>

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

<p align="center"><img src="assets/boot.svg" alt="Clone, build, install, enjoy" width="100%"></p>

**01. Clone and configure**

```bash
git clone https://github.com/iMaBoLi/TNTSelf.git
cd TNTSelf
cp .env.example .env
```

**02. Launch with Docker**

```bash
docker build -t tntself .
docker run -d --name tntself --env-file .env -v tntself-data:/data tntself
```

**03. Install your self**

Send `/start` to your manager bot, share your own number with the contact button, choose **Install Self**, then log in (code and two step password) or import a StringSession. Installing needs an active subscription, or an ID listed in `ADMINS`.

**04. Say hello**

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

<p align="center"><img src="assets/flow.svg" alt="You, manager bot, session, database, userbot, plugins, Telegram and APIs" width="100%"></p>

## One Secretary Reply

<p align="center"><img src="assets/secretary.svg" alt="Someone writes, Self waits 30 seconds, the secretary replies" width="100%"></p>

The reply is marked with a robot sign and copied to the realm chat.

## Build Your Own Plugin

<p align="center"><img src="assets/plugin.svg" alt="Plugin code being typed" width="100%"></p>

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

<p align="center"><img src="assets/config.svg" alt="Main settings" width="100%"></p>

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

<p align="center"><img src="assets/radar.svg" alt="Quick fixes" width="100%"></p>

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

<p align="center"><img src="assets/safety.svg" alt="Keep your session private" width="100%"></p>

> [!WARNING]
> A session string gives full access to a Telegram account. Never share it, your login code or your 2FA password. Keep the manager bot private and check the admin IDs.

> [!NOTE]
> AI features such as the Secretary, Summary and Suggest send message text to external AI services. Anti Delete keeps only messages received while it is on, and its cache is cleared on restart.

Userbots are subject to Telegram's terms. Automating an account too aggressively can get it limited; use it responsibly.

<a id="persian"></a>

## فارسی

<p align="center"><img src="assets/persian.svg" alt="راهنمای فارسی" width="100%"></p>

<div dir="rtl">

**TNT Self** سلف‌بات تلگرام با بیش از ۲۵۰ پلاگین است. ربات مدیر اکانت را نصب می‌کند و بعد همهٔ قابلیت‌ها با یک دستور نقطه‌دار روی اکانت خودتان اجرا می‌شوند.

- راهنمای همهٔ دستورها: `.Help`
- منشی هوشمند در پیوی: `.Secretary On`
- نگه داشتن پیام‌های پاک‌شده: `.AntiDelete On`
- آینه کردن کانال: `.MirrorAdd`
- هشدار قیمت دلار و طلا و ارز دیجیتال: `.Alert`
- بازی گروهی با سکه و جدول برترین‌ها: `.GMHokm` و `.CoinTop`

برای نصب، `.env` را پر کنید و با Docker اجرا کنید. بخش [Boot Sequence](#boot-sequence) همهٔ مراحل را دارد.

</div>

<p align="center"><img src="assets/footer.svg" alt="TNT Self" width="100%"></p>

<div align="center">

Version in [`VERSION`](VERSION) · Notes in [`CHANGELOG.md`](CHANGELOG.md) · Working rules in [`RULES.md`](RULES.md)

</div>
