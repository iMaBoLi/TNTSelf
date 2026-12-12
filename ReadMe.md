<p align="center">
  <img src="https://i0.wp.com/images.hive.blog/DQmZgGvu6YXrMNyDb4wVURLV14WNNSYs58R1kY64HNMSmCL/hive-didver1.gif" alt="TNTSelf">
</p>

<h1 align="center">TNT Self</h1>

<p align="center">
  Telegram userbot and account manager with a plugin-based feature set.
  <br>
  <strong>Version 1.13.0</strong>
</p>

<p align="center">
  <a href="https://github.com/iMaBoLi/TNTSelf/tree/railway">Railway branch</a>
  ·
  <a href="CHANGELOG.md">Changelog</a>
  ·
  <a href="RAILWAY.md">Railway deployment</a>
</p>

## Overview

TNTSelf is a Telegram automation and self-account management project. It consists of:

- A Telegram manager bot for installing, managing and removing user sessions.
- A plugin-based userbot with utility, media, account, group and automation features.
- Per-account settings and databases.
- Plugin loading with isolated failure handling and diagnostic reporting.
- PostgreSQL persistence for Railway deployments.

## Features

- Guided self installation through the manager bot.
- Telegram login-code and two-step-verification support.
- Persistent user sessions stored in PostgreSQL.
- Account expiry and administrator-managed access.
- Per-user settings and timezone configuration.
- Plugin help center and command statistics.
- Admin panel for user/session management and database exports.
- Runtime/plugin error reporting to a configured Telegram log group.
- Docker-based deployment and persistent download storage.

## Requirements

- Python 3.11.
- Telegram API credentials from [my.telegram.org](https://my.telegram.org).
- A Telegram bot StringSession for the manager bot.
- PostgreSQL for Railway/production deployments.
- FFmpeg and the system libraries listed in the Dockerfile.

## Configuration

Create a `.env` file from `.env.example` and configure:

| Variable | Required | Description |
|---|---:|---|
| `API_ID` | Yes | Telegram API ID |
| `API_HASH` | Yes | Telegram API hash |
| `BOT_SESSION` | Yes | Manager bot Telethon StringSession |
| `DATABASE_URL` | Production | PostgreSQL connection URL |
| `LOG_GROUP_ID` | Recommended | Private group for startup/runtime errors |
| `SESSIONS_JSON` | No | Optional initial user sessions as a JSON object |
| `ADMINS` | No | Comma-separated administrator Telegram IDs |
| `CHANNELS` | No | Required subscription channel usernames |
| `REALM` | No | Startup/log chat ID |
| `BACKFILES` | No | Destination for redacted database snapshots |
| `MAINPATH` | No | Download path; use `/data/downloads/` on Railway |
| `MAX_SIZE` | No | Maximum media size in bytes |

Example initial sessions value:

```json
{"User-123456789":"YOUR_TELETHON_STRING_SESSION"}
```

New sessions installed through the manager bot are saved in PostgreSQL automatically and restored when the service restarts. You do not need to update `SESSIONS_JSON` after each installation.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Fill in the required environment variables.
python -m TNTSelf
```

On Windows, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

Without `DATABASE_URL`, local development uses SQLite. Production and Railway deployments should use PostgreSQL.

## Deploy on Railway

See [RAILWAY.md](RAILWAY.md) for the complete deployment guide.

1. Create a PostgreSQL service.
2. Set the required Telegram environment variables and reference PostgreSQL's `DATABASE_URL`.
3. Deploy the `railway` branch using the included Dockerfile.
4. Attach a persistent Volume mounted at `/data`.
5. Set `MAINPATH=/data/downloads/` and configure `LOG_GROUP_ID`.

The application runs as a background Telegram worker and does not need a public web domain.

## Manager bot installation flow

1. Open the manager bot and send `/start`.
2. Select **Install Self**.
3. Share your own phone number with Telegram's contact-sharing button.
4. Enter the login code sent by Telegram.
5. If enabled, enter your account's two-step-verification password.
6. The authorized session is saved to PostgreSQL and the userbot is initialized.

**Security:** never share login codes or 2FA passwords with other people. A StringSession is a credential that can grant access to the Telegram account. Keep the manager bot private and review the configured administrator IDs carefully.

## Administration

Manager bot commands:

- `/panel` — open the administrator panel.
- `/user` — open a user's management panel.
- `/setting` — configure personal settings and time zone.
- `/reload` — reload event handlers and plugins.
- `/id` — show your Telegram user ID.

Userbot commands:

- `.Ping` — show only Telegram API response time.
- `.Info` — show Self account, uptime, platform and runtime information.

Administrator-only diagnostics:

- `.Usage` — show server uptime, memory, disk and platform details.
- `.Logs`, `.Ls`, `.File`, `.Cat` — inspect and export server files.
- `.STest` — measure server network performance.
- `.Run` and `.Sh` — execute Python or shell commands on the host. These commands grant remote code execution and must only be available to trusted administrators.

The manager bot supports English and Persian language preferences. Manager-bot and Self-account languages are configured separately, with per-user and per-account selections.

Sensitive admin actions and session/database exports are restricted to IDs in `ADMINS`.

## Versioning

The canonical release number is in `VERSION`. The package and Docker image use the same version. See [CHANGELOG.md](CHANGELOG.md) for changes.

## Notes

- Redis is not used.
- Keep PostgreSQL and the Railway Volume attached between deployments.
- Backups generated by the bot redact session strings and common credential fields.
- Third-party plugins may require their own API keys or external services.

## 1.18.0 additions (summary)
- Central translations in `TNTSelf/locales/` (en/fa) with validation; `DEFAULT_LANGUAGE` env.
- DB migrations, `.DBBackup` / `.DBBackups` / `.DBRestore`, `.Health` dashboard (admins only).
- Plugin registry with duplicate-command detection; security fixes in `Quicks` and `Mega`.
- Tests: `pip install pytest && pytest tests`; offline plugin load check: `python tools/smoke_load.py`.

### Scope of this release (honest status)
The codebase is ~20k lines in 190 modules. This release is an incremental, verified upgrade; it is **not** a
line-by-line rewrite of every plugin. Still outstanding: most plugin-level `STRINGS` (English literals and the
`Help_fa` helper in `MainHelp`) have not yet been moved to `locales/`; no runtime plugin enable/disable/reload
UI; no Event-Bus/Hook API. Nothing was removed to achieve this. See `docs/COMPARISON.md`, `TEST_REPORT.md`.
