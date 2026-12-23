# Railway Agent web

Web version of `TNTSelf/plugins/ai/Railway.py`.

| Variable | Required | Description |
|---|---|---|
| `WEB_PASSWORD` | Yes | Password of the site |
| `DATABASE_URL` | Production | PostgreSQL URL; without it a local SQLite file is used |
| `PORT` | No | Default 8080 |

On Railway set the service root directory to `web`. Run one replica only.
