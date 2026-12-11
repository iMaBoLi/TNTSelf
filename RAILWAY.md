# Deploy TNTSelf on Railway

## 1. Create the database

1. Open your Railway project.
2. Select **New → Database → PostgreSQL**.
3. Wait until PostgreSQL is provisioned.
4. In the TNTSelf service, add a reference variable:
   `DATABASE_URL=${{Postgres.DATABASE_URL}}`
   Replace `Postgres` with the exact name of your database service.

The application creates the `TNTDB` table automatically on first startup.

## 2. Configure the bot service

Connect this repository to a Railway service and deploy from the `railway` branch. Railway detects the root `Dockerfile`.

Set these variables in the TNTSelf service:

- `API_ID`: Telegram API ID
- `API_HASH`: Telegram API hash
- `BOT_SESSION`: bot Telethon StringSession
- `SESSIONS_JSON`: JSON object containing user session strings
- `DATABASE_URL`: reference to PostgreSQL's `DATABASE_URL`
- `MAINPATH`: `/data/downloads/`

Do not put real credentials in Git or in the Docker image.

Example `SESSIONS_JSON` shape (replace the placeholder with actual session strings):

```json
{"User-123456789":"YOUR_TELETHON_SESSION"}
```

## 3. Persist downloaded files

Add a Railway Volume to the TNTSelf service and mount it at:

```
/data
```

The container stores downloads under `/data/downloads/`. PostgreSQL stores bot settings and user data; the Volume stores downloaded media.

## 4. Deploy

Deploy the `railway` branch. The Docker image starts the bot with:

```bash
python -m TNTSelf
```

This is a background Telegram worker, so it does not need a public HTTP domain or a web health-check endpoint.

## Local development

Without `DATABASE_URL`, the database adapter uses a local SQLite file named `TNTSELF.db`. For Railway, always set `DATABASE_URL` so PostgreSQL is selected.
