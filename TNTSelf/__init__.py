from TNTSelf.MultiClients import MultiClients
from logging import INFO, getLogger, basicConfig, FileHandler, StreamHandler
from traceback import format_exc
import time
import sys

__version__ = "3.10.6"

LOGS = getLogger("TNTSelf")
basicConfig(
    format="[%(levelname)s - %(asctime)s] -> %(name)s : %(message)s",
    level=INFO,
    datefmt="%H:%M",
    handlers=[FileHandler("TNT.log"), StreamHandler()],
)

LOGS.info("• Login To Accounts And Bots ...")

MAINCONFIG = "../tmp/config.txt"
DATA = open(MAINCONFIG, "r").read()
SESSIONS = eval(DATA)

client = MultiClients(sessions=SESSIONS, logger=LOGS)
if not client.clients:
    LOGS.error("• Sorry, Nothing Account For Setup!")
    sys.exit()

LOGS.info("• Logins To Account And Bots Was Completed!")

client.LOGS = LOGS
client.__version__ = __version__
client.START_TIME = time.time()