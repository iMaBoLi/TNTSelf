from TNTSelf import client
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import jdatetime
import requests
import os

__NAME__ = "Time"
__INFO__ = {
    "Help": "To Get Time And Date Information!",
    "Commands": {
        "{CMD}Time": {
            "Help": "To Get Full Time"
        }
    }
}

client.HELP.update({__NAME__: __INFO__})


STRINGS = {
    "time": "**{STR} UTC Time:** ( `{}` )\n"
            "**{STR} UTC Date:** ( `{}` )\n\n"
            "**{STR} Region:** ( `{}` )\n"
            "**{STR} Local Time:** ( `{}` )\n"
            "**{STR} Local Date:** ( `{}` )\n"
            "**{STR} Day:** ( `{}` )\n"
            "**{STR} Month:** ( `{}` )\n\n"
            "**{STR} Jalali Date:** ( `{}` )",
}


@client.Command(command="Time")
async def time(event):
    await event.edit(client.STRINGS["wait"])
    utc_now = datetime.now(timezone.utc)
    userid = event.sender_id
    settings = client.DB.get_key(
        f"SETTING_{userid}"
    ) or {}
    region = settings.get(
        "DEFAULT_REGION",
        "Asia/Tehran"
    )

    local_now = utc_now.astimezone(
        ZoneInfo(region)
    )
    jalali = jdatetime.datetime.fromgregorian(
        datetime=local_now
    )


    text = client.getstrings(STRINGS)["time"].format(
        utc_now.strftime("%H:%M"),
        utc_now.strftime("%Y/%m/%d"),

        region,

        local_now.strftime("%H:%M"),
        local_now.strftime("%Y/%m/%d"),

        local_now.strftime("%A"),
        local_now.strftime("%B"),

        jalali.strftime("%Y/%m/%d"),
    )
    await event.edit(text)