import json
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

from TNTSelf import client
from TNTSelf.compat import send_file
from .common import redact_sensitive


async def sendfiles():
    if not client.BACKFILES:
        return
    # Export only the application database; credentials and sessions are redacted.
    raw = client.DB.export_db()
    raw = redact_sensitive(raw)

    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".json", delete=False) as stream:
        json.dump(raw, stream, ensure_ascii=False, indent=2)
        path = Path(stream.name)
    try:
        await send_file(client.bot, 
            client.BACKFILES, str(path),
            caption="**֍ 🗂 TNTSelf Database Snapshot (Credentials Redacted)**",
        )
    finally:
        path.unlink(missing_ok=True)


client.scheduler.add_job(
    sendfiles, "cron", hour="*/6", timezone=ZoneInfo("Asia/Tehran"),
    id="bot_database_backup", replace_existing=True,
)
