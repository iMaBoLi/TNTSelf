# Changelog

## 1.9.0 — Railway preparation

- Replace startup flow with asynchronous bot and user-session initialization.
- Add graceful shutdown for Telegram clients, auxiliary bots, scheduler and database connections.
- Remove Redis configuration, adapter and runtime dependency; PostgreSQL is the Railway database.
- Require DATABASE_URL on Railway to prevent accidental use of ephemeral SQLite.
- Report plugin import failures, including the exception and traceback, to LOG_GROUP_ID.
- Replace private MTProto transfer implementation with Telethon's supported upload/download API and configurable 512 KiB transfer parts.
- Improve transfer progress callbacks and cleanup incomplete downloads.
- Harden helper, HTTP, YouTube, news scraper, collage and utility edge cases.
- Add static syntax and repository regression checks.

### Deployment notes

Set API_ID, API_HASH, BOT_SESSION, SESSIONS_JSON, DATABASE_URL and LOG_GROUP_ID in Railway.
Attach a Volume at /data and set MAINPATH=/data/downloads/.
