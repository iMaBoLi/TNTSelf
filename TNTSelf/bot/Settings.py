from TNTSelf import client
from telethon import types, Button
from .Menus import setting_menu
import json
import os

STRINGS = {
    "setting": "**{STR} Hi {}!**\n\n**{STR} Welcome To Settings Panel For Your Self:**",
    "setregion": "**{STR} Please Choose Your Region To Set For Default Region:**\n\n**{STR} Current Default Region Is:** ( `{}` )",
    "setdregion": "**{STR} The Default Region Has Been Set To:** ( `{}` - [`{}`] )",
}

REGIONS = {
    "iRan 🇮🇷": "Asia/Tehran",
    "iNdia 🇮🇳": "Asia/Kolkata",
    "iNdonesia 🇮🇩": "Asia/Jakarta",
    "United States 🇺🇸 (NY)": "America/New_York",
    "United States 🇺🇸 (LA)": "America/Los_Angeles",
    "Canada 🇨🇦": "America/Toronto",
    "United Kingdom 🇬🇧": "Europe/London",
    "Germany 🇩🇪": "Europe/Berlin",
    "France 🇫🇷": "Europe/Paris",
    "Italy 🇮🇹": "Europe/Rome",
    "Spain 🇪🇸": "Europe/Madrid",
    "Netherlands 🇳🇱": "Europe/Amsterdam",
    "Switzerland 🇨🇭": "Europe/Zurich",
    "Sweden 🇸🇪": "Europe/Stockholm",
    "Norway 🇳🇴": "Europe/Oslo",
    "Poland 🇵🇱": "Europe/Warsaw",
    "Turkey 🇹🇷": "Europe/Istanbul",
    "Russia 🇷🇺": "Europe/Moscow",
    "China 🇨🇳": "Asia/Shanghai",
    "Japan 🇯🇵": "Asia/Tokyo",
    "South Korea 🇰🇷": "Asia/Seoul",
    "UAE 🇦🇪": "Asia/Dubai",
    "Saudi Arabia 🇸🇦": "Asia/Riyadh",
    "Qatar 🇶🇦": "Asia/Qatar",
    "Australia 🇦🇺 (Sydney)": "Australia/Sydney",
    "New Zealand 🇳🇿": "Pacific/Auckland",
    "Brazil 🇧🇷": "America/Sao_Paulo",
    "Mexico 🇲🇽": "America/Mexico_City",
    "South Africa 🇿🇦": "Africa/Johannesburg",
    "Egypt 🇪🇬": "Africa/Cairo",
}

@client.BotCommand(pattern="/setting", onlysubs=True)
async def settingpanel(event):
    mention = client.functions.mention(event.sender)
    text = client.getstrings(STRINGS)["setting"].format(mention)
    buttons = setting_menu(event.sender_id)
    await event.reply(text, buttons=buttons)

@client.Callback(data=r"SetRegion:(.*)", onlysubs=True)
async def setregion(event):
    userid = int(event.data_match.group(1).decode("utf-8"))

    settings = client.DB.get_key(f"SETTING_{userid}") or {}

    region = settings.get("DEFAULT_REGION", "---")

    text = client.getstrings(STRINGS)["setregion"].format(region)

    buttons = []

    for nregion, timezone in REGIONS.items():
        if timezone == region:
            fregion = nregion + " " + client.STRINGS["inline"]["On"]
        else:
            fregion = nregion

        buttons.append(
            Button.inline(
                f"• {fregion}",
                data=f"SetDRegion:{userid}:{nregion}"
            )
        )

    buttons = client.functions.chunker(buttons, [3, 2])

    await event.edit(text, buttons=buttons)


@client.Callback(data=r"SetDRegion:(.*):(.*)", onlysubs=True)
async def setdefaultregion(event):
    userid = int(event.data_match.group(1).decode("utf-8"))

    region = event.data_match.group(2).decode("utf-8"))

    settings = client.DB.get_key(f"SETTING_{userid}") or {}

    timezone = REGIONS[region]

    settings["DEFAULT_REGION"] = timezone

    client.DB.set_key(
        f"SETTING_{userid}",
        settings
    )

    text = client.getstrings(STRINGS)["setdregion"].format(
        region,
        timezone
    )

    buttons = []

    for nregion, tz in REGIONS.items():
        if tz == timezone:
            fregion = nregion + " " + client.STRINGS["inline"]["On"]
        else:
            fregion = nregion

        buttons.append(
            Button.inline(
                f"• {fregion}",
                data=f"SetDRegion:{userid}:{nregion}"
            )
        )

    buttons = client.functions.chunker(buttons, [3, 2])

    await event.edit(text, buttons=buttons)