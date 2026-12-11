# Changelog

## 1.12.0 — Manager bot rewrite, English UI and diagnostics

- Rebuild the helper/manager bot modules with consistent callback routing and safer user flows.
- Rewrite self installation: validate the shared phone contact, request Telegram login code, support 2FA, handle Telegram flood/invalid-code errors, and always close temporary clients.
- Persist newly installed user StringSessions in PostgreSQL so they survive Railway restarts; retain optional JSON-file persistence for local deployments.
- Initialize the global database once before loading user sessions; avoid resetting the database during client initialization.
- Restrict administrative callbacks and sensitive session/database exports to configured admins.
- Remove unsafe eval-based parsing from user and admin input flows.
- Improve user expiry accounting, session-disconnect handling, reconnect behavior, uninstall cleanup and manager menus.
- Redact session strings and credentials from database exports and scheduled backups.
- Translate every manager-bot message, prompt, button and status notification into English, with consistent icons and separators.\n- Redesign the Ping plugin with API response timing, uptime and a clear online status display.\n- Rename and rewrite the Usage plugin with server resource overview, safer temporary-file handling, bounded command execution and network diagnostics.\n- Remove the tests directory and simplify the CI workflow to Python compilation checks.\n- Translate every manager-bot message, prompt, button and status notification into English, with consistent icons and separators.
- Redesign the Ping plugin with API response timing, uptime and a clear online status display.
- Rename and rewrite the Usage plugin with server resource overview, safer temporary-file handling, bounded command execution and network diagnostics.
- Remove the tests directory and simplify the CI workflow to Python compilation checks.
- Rewrite help, settings, panel, pricing, purchase and backup screens.
- Update README and Railway deployment documentation.

## 1.9.0 — Railway preparation

- Replace startup flow with asynchronous bot and user-session initialization.
- Remove Redis configuration, adapter and runtime dependency; PostgreSQL is the Railway database.
- Require DATABASE_URL on Railway to prevent accidental use of ephemeral SQLite.
- Report plugin import failures, including the exception and traceback, to LOG_GROUP_ID.
- Replace fragile private MTProto transfer code with Telethon's supported upload/download API and 512 KiB maximum chunks.
- Harden helper, HTTP, YouTube, news scraper, collage and utility edge cases.
- Add static syntax and repository regression checks.

### Deployment notes

Set API_ID, API_HASH, BOT_SESSION, DATABASE_URL and LOG_GROUP_ID in Railway. SESSIONS_JSON is optional for initial user sessions; newly installed sessions are stored in PostgreSQL. Attach a Volume at /data and set MAINPATH=/data/downloads/.
