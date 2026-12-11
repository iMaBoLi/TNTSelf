# Changelog

## 1.12.0 — Manager Bot, English UI and Diagnostics

- Rebuild the manager bot interface with consistent menus, callback handling and safer user flows.
- Rewrite Self installation with phone-contact validation, Telegram login codes, 2FA support and clearer error handling.
- Persist newly installed StringSessions in PostgreSQL so they survive Railway restarts; retain optional JSON-file persistence for local deployments.
- Improve account expiry tracking, session reconnection, uninstall cleanup and administrator tools.
- Restrict administrative callbacks and sensitive session/database exports to configured administrators.
- Redact session strings and credentials from database exports and scheduled backups.
- Translate all manager-bot messages, prompts, buttons and status notifications into English.
- Standardize message styling, icons, headings and separators across the manager bot.
- Redesign the Ping plugin with Telegram API response timing, uptime and online status.
- Rename `Usages.py` to `Usage.py` and rebuild it with server resource information, file utilities, network diagnostics and administrator-only execution tools.
- Add Ping and Usage to the Help Center.
- Remove the `tests` directory and update the CI workflow to compile Python modules without a test-suite step.
- Update the README and Railway deployment documentation.

## 1.9.0 — Railway Preparation

- Replace startup flow with asynchronous bot and user-session initialization.
- Remove Redis configuration, adapter and runtime dependency; PostgreSQL is the Railway database.
- Require `DATABASE_URL` on Railway to prevent accidental use of ephemeral SQLite.
- Report plugin import failures, including the exception and traceback, to `LOG_GROUP_ID`.
- Replace fragile private MTProto transfer code with Telethon's supported upload/download API and 512 KiB maximum chunks.
- Harden helper, HTTP, YouTube, news scraper, collage and utility edge cases.
- Add a GitHub Actions workflow for Python syntax compilation.

### Deployment Notes

Set `API_ID`, `API_HASH`, `BOT_SESSION`, `DATABASE_URL` and `LOG_GROUP_ID` in Railway. `SESSIONS_JSON` is optional for initial user sessions; newly installed sessions are stored in PostgreSQL. Attach a Volume at `/data` and set `MAINPATH=/data/downloads/`.
