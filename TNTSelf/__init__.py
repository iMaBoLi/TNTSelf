from TNTSelf.Clients import MultiClients
from logging import INFO, getLogger, basicConfig, FileHandler, StreamHandler
from traceback import format_exc
import time
import sys
import glob

__version__ = "3.10.6"

LOGS = getLogger("TNTSelf")
basicConfig(
    format="%(asctime)s | %(message)s",
    level=INFO,
    datefmt="%H:%M",
    handlers=[FileHandler("TNT.log"), StreamHandler()],
)

LOGS.info("• Login To Accounts And Bots ...")

MAINCONFIG = "../tmp/config.json"
DATA = open(MAINCONFIG, "r").read()
SESSIONS = eval(DATA)

client = MultiClients(sessions=SESSIONS, logger=LOGS)
if not client.clients:
    LOGS.error("• Sorry, Nothing Account For Setup!")
    sys.exit()

LOGS.info("• Logins To Account And Bots Was Completed!")

client.LOGS = LOGS
client.PLUGINS = sorted(glob.glob(f"TNTSelf/plugins/*.py"))
client.__version__ = __version__
client.START_TIME = time.time()