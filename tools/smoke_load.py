# BOT_TOKEN below is a dummy value, not a secret.
"""Import every plugin with fake credentials and an in-memory SQLite DB.
Does not connect to Telegram. Prints failures; exit 1 if any."""
import os, sys, tempfile
tmp = tempfile.mkdtemp()
os.environ.update(API_ID="1", API_HASH="x" * 32, BOT_TOKEN="123456:dummy-token-not-a-secret", SESSIONS_JSON="{}",
                  SQLITE_PATH=f"{tmp}/s.db", MAINPATH=f"{tmp}/dl/", BACKUP_DIR=f"{tmp}/bk")
for k in ("DATABASE_URL", "RAILWAY_PROJECT_ID", "RAILWAY_ENVIRONMENT"):
    os.environ.pop(k, None)
sys.path.insert(0, os.getcwd())
from TNTSelf import client, functions
from TNTSelf.functions.registry import REGISTRY
client.functions = functions
functions.add_vars()
import glob
files = sorted(glob.glob("TNTSelf/plugins/*.py") + glob.glob("TNTSelf/plugins/games/*.py")) if os.getenv("TNT_ALL") else client.PLUGINS
fails = functions.load_plugins(files)
fails.update({f"bot/{k}": v for k, v in functions.load_plugins(client.bot.PLUGINS).items()})
print("summary:", REGISTRY.summary())
for n, d in fails.items():
    print("FAIL", n, d["error"])
print("duplicates:", REGISTRY.duplicates[:10])
sys.exit(1 if fails else 0)
