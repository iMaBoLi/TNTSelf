from TNTSelf import client
import jdatetime
from datetime import datetime

__INFO__ = {
    "Category": "Usage",
    "Name": "Convert Date",
    "Info": {
        "Help": "Convert Between Persian (Solar Hijri) And Gregorian Dates",
        "Commands": {
            "{CMD}ConvertDate <YYYY/MM/DD>": {
                "Help": "Convert Gregorian Date To Persian Date",
            },
            "{CMD}ConvertEnDate <YYYY/MM/DD>": {
                "Help": "Convert Persian Date To Gregorian Date",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "fatoen": "**{STR} Persian Date:** ( `{}` )\n**{STR} Gregorian Date:** ( `{}` )",
    "entofa": "**{STR} Gregorian Date:** ( `{}` )\n**{STR} Persian Date:** ( `{}` )",
}
 
@client.Command(command=r"ConvertDate (\d{4}\/\d{2}\/\d{2})")
async def converttogregorian(event):
    await event.edit(client.STRINGS["wait"])
    date_str = event.pattern_match.group(1)
    persian_date = jdatetime.date(*map(int, date_str.split("/")))
    gregorian_date = persian_date.togregorian().strftime("%Y/%m/%d")
    text = client.getstrings(STRINGS)["fatoen"].format(date_str, gregorian_date)
    await event.edit(text)
    
@client.Command(command=r"ConvertEnDate (\d{4}\/\d{2}\/\d{2})")
async def converttopersian(event):
    await event.edit(client.STRINGS["wait"])
    date_str = event.pattern_match.group(1)
    gregorian_date = datetime.strptime(date_str, "%Y/%m/%d")
    persian_date = jdatetime.date.fromgregorian(day=gregorian_date.day, month=gregorian_date.month, year=gregorian_date.year)
    persian_date = persian_date.strftime("%Y/%m/%d")
    text = client.getstrings(STRINGS)["entofa"].format(date_str, persian_date)
    await event.edit(text)