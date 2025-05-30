import os

SESDIR = "../config.json"
if os.path.exists(SESDIR):
    SESFILE = open(SESDIR, "r").read()
    SESSIONS = eval(SESFILE)
else:
    SESFILE = open(SESDIR, "w").write(str({}))
    SESSIONS = {}

APIID = 22881256
APIHASH = "11c05c7c8eec71bb2c940571dca3cc95"

BOT_SESSION = "1ApWapzMBu2tT0lK2pnv4nF2pc_pCBk5evodRGCD4miuaT-75sM16GqZ-Ak4o_ozy0nCUr6U9kYmg8rlCpoUHADrEsQiPj3ENI4xsvgvYoSFSzSIswaheNLPpb3oLZoG01SMXfIsJu07LAnXkkBEhfBy2SEUTuqoNFjFroibbdrcLzJH_3IaZZtf2lwy2AUdSx7TD0JgKM1wr2UwnxN-sjJ8C4S7RIZdEjNMe5Cx-dAFYNuZHGY40ZWQg8WbXcbDsCXCrB8lLDICEHfJHxOFws2BCN2p5MneLvza7xi-hQMU2dNxsYmHhzI3Mrs-7sm9TQhXQxomiBhsW1IvU-RSuzr8r40ESNMQ="

REDIS_URL = "redis-15571.c242.eu-west-1-2.ec2.redns.redis-cloud.com"
REDIS_PORT = "15571"
REDIS_PASS = "EJ8j39GwZSxUcpTRU2rQnwjIY54rdT9P"

ADMINS = [7674936166, 7784093730, 6565468407]

CHANNELS = ["TNT_Self"]
REALM = -1002491513844

MAX_SIZE = 1000 * 1048576

MAINPATH = "downloads/"
