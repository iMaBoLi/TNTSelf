# Installation
Local: `python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt`, copy `.env.example` to `.env`,
fill `API_ID`, `API_HASH`, `BOT_TOKEN` (or `BOT_SESSION`), export the variables, run `python -m TNTSelf` from the repository root.
Without `DATABASE_URL`, SQLite (`SQLITE_PATH`, default `./TNTSELF.db`) is used locally. Railway: see `RAILWAY.md`
(PostgreSQL required, volume at `/data`, set `BACKUP_DIR=/data/backups`).
