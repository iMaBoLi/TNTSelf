from TNTSelf import client
from telethon import TelegramClient
from telethon.sessions import StringSession

BOTCONFIG = "../tmp/botconfig.json"
DATA = open(BOTCONFIG, "r").read()
SESSION = eval(DATA)

api_id = SESSION["api_id"]
api_hash = SESSION["api_hash"]
botsession = SESSION["botsession"]

client.LOGS.info("• Setup Main Bot ...")
BOT = TelegramClient(
    session=StringSession(botsession),
    api_id=int(api_id),
    api_hash=api_hash,
).start()
client.LOGS.info("• Setup Main Bot Completed!")

BOT.DB = client.DB
BOT.client = client
BOT.ADMIN = 7784093730