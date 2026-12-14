# Deploy TNTSelf on Railway

## 1. Create PostgreSQL

1. Open your Railway project.
2. Select **New → Database → PostgreSQL**.
3. In the TNTSelf service, add a reference variable:
   `DATABASE_URL=${{Postgres.DATABASE_URL}}`
   Replace `Postgres` with the exact name of your database service.

The application creates the `TNTDB` table automatically.

## 2. Configure the bot service

Connect this repository to a Railway service and deploy the `railway` branch. Railway detects the root Dockerfile.

Required variables:

- `API_ID`: Telegram API ID.
- `API_HASH`: Telegram API hash.
- `BOT_TOKEN`: manager bot token from @BotFather (or `BOT_SESSION`: a Pyrogram/Telethon StringSession of the bot).
- `DATABASE_URL`: Railway PostgreSQL reference.
- `LOG_GROUP_ID`: Telegram group ID for plugin and runtime error reports.

Optional variables:

- `SESSIONS_JSON`: JSON object with pre-existing user sessions. New sessions created from the manager bot are saved in PostgreSQL and restored on restart.
- `ADMINS`: comma-separated Telegram user IDs allowed to use admin tools.
- `CHANNELS`: comma-separated subscription channel usernames.
- `REALM`: main log/startup chat ID.
- `BACKFILES`: private Telegram chat/channel for redacted database snapshots.
- `MAINPATH`: download directory; use `/data/downloads/`.
- `MAX_SIZE`: maximum media size in bytes.
- `DB_SSLMODE`: PostgreSQL SSL mode; default `require`.

Do not commit credentials, StringSessions, or real environment files.

## 3. Persistent files

Attach a Railway Volume to the TNTSelf service and mount it at `/data`. Downloads are stored under `/data/downloads/`. PostgreSQL stores account settings, expiry information and installed user sessions.

## 4. Install a user session

A user opens the manager bot, chooses **Install Self**, and shares their own Telegram phone contact using Telegram's contact button. The bot requests the login code and, when enabled, the account's 2FA password. The resulting session is stored in PostgreSQL.

Never share login codes or 2FA passwords with anyone. Treat the manager bot and its configured administrators as trusted operators because session credentials provide account access.

## 5. Start and health checks

The container runs:

```bash
python -m TNTSelf
```

TNTSelf is a background Telegram worker; it does not require a public HTTP domain. Startup plugin errors are written to the application log and forwarded to `LOG_GROUP_ID`.

## Version

The canonical version is stored in `VERSION` and mirrored by `TNTSelf.__version__` and the Docker image. See `CHANGELOG.md`.

Redis is not used or required. Local development may use SQLite when `DATABASE_URL` is absent; Railway must always use PostgreSQL.
