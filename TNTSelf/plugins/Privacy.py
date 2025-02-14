from TNTSelf import client
from telethon import functions, types, Button

__INFO__ = {
    "Category": "Settings",
    "Name": "PrivacySettings",
    "Info": {
        "Help": "Manage Privacy Settings for Telegram Account",
        "Commands": {
            "{CMD}privacy": {
                "Help": "Show Privacy Settings",
                "Input": {},
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "privacy_menu": "**Privacy Settings Menu**\n\nChoose an option to change:",
    "setting_updated": "**Privacy setting updated successfully!**",
    "error": "**An error occurred while updating the setting.**",
}

@client.Command(command="privacy")
async def privacy_menu(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "Privacy")
    await res[0].click(event.chat_id)
    await event.delete()
    
@client.Inline(pattern="Privacy")
async def inlinepriv(event):
    buttons = [
        [Button.inline("Last Seen & Online", b"last_seen")],
        [Button.inline("Profile Photo", b"profile_photo")],
        [Button.inline("Forwarded Messages", b"forwarded_msgs")],
        [Button.inline("Calls", b"calls")],
        [Button.inline("Groups & Channels", b"groups_channels")],
    ]
    await event.answer([event.builder.article("TNTSelf - Privacy", text=STRINGS["privacy_menu"], buttons=buttons)])

async def update_privacy(event, key):
    buttons = [
        [Button.inline("Everybody", f"{key}:all".encode())],
        [Button.inline("My Contacts", f"{key}:contacts".encode())],
        [Button.inline("Nobody", f"{key}:nobody".encode())],
    ]
    await event.edit(f"**Set {key.replace('_', ' ').title()}**", buttons=buttons)

@client.Callback(data=b"last_seen")
async def change_last_seen(event):
    await update_privacy(event, "last_seen")

@client.Callback(data=b"profile_photo")
async def change_profile_photo(event):
    await update_privacy(event, "profile_photo")

@client.Callback(data=b"forwarded_msgs")
async def change_forwarded_msgs(event):
    await update_privacy(event, "forwarded_msgs")

@client.Callback(data=b"calls")
async def change_calls(event):
    await update_privacy(event, "calls")

@client.Callback(data=b"groups_channels")
async def change_groups_channels(event):
    await update_privacy(event, "groups_channels")

@client.Callback(data=b"last_seen:.*")
@client.Callback(data=b"profile_photo:.*")
@client.Callback(data=b"forwarded_msgs:.*")
@client.Callback(data=b"calls:.*")
@client.Callback(data=b"groups_channels:.*")
async def set_privacy(event):
    data = event.data.decode().split(":")
    key, value = data[0], data[1]
    values = {
        "all": types.InputPrivacyValueAllowAll(),
        "contacts": types.InputPrivacyValueAllowContacts(),
        "nobody": types.InputPrivacyValueDisallowAll(),
    }
    keys = {
        "last_seen": types.InputPrivacyKeyStatusTimestamp(),
        "profile_photo": types.InputPrivacyKeyProfilePhoto(),
        "forwarded_msgs": types.InputPrivacyKeyForwards(),
        "calls": types.InputPrivacyKeyPhoneCall(),
        "groups_channels": types.InputPrivacyKeyChatInvite(),
    }
    try:
        await event.client.user(functions.account.SetPrivacyRequest(
            key=keys[key],
            rules=[values[value]]
        ))
        await event.edit(STRINGS["setting_updated"])
    except Exception as e:
        await event.edit(STRINGS["error"])
        print(e)