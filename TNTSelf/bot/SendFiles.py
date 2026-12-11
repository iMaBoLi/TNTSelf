import json
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

from TNTSelf import client


async def sendfiles():
    if not client.BACKFILES:
        return
    # Export only the application database; credentials and sessions are redacted.
    raw = client.DB.export_db()
    sensitive = ("session", "token", "password", "api_hash")
    def redact(value):
        if isinstance(value, dict):
            return {
                key: ("[REDACTED]" if any(word in str(key).lower() for word in sensitive) else redact(item))
                for key, item in value.items()
            }
        if isinstance(value, list):
            return [redact(item) for item in value]
        return value

    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".json", delete=False) as stream:
        json.dump(redact(raw), stream, ensure_ascii=False, indent=2)
        path = Path(stream.name)
    try:
        await client.bot.send_file(
            client.BACKFILES, str(path),
            caption="🗂 TNTSelf database snapshot (credentials redacted)",
        )
    finally:
        path.unlink(missing_ok=True)


client.scheduler.add_job(
    sendfiles, "cron", hour="*/6", timezone=ZoneInfo("Asia/Tehran"),
    id="bot_database_backup", replace_existing=True,
)
