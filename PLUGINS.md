# Plugins
Every file in `TNTSelf/plugins/` (and `plugins/games/`) is auto-discovered and imported independently; a failing plugin is
recorded in the registry (`.Health`) and reported to `LOG_GROUP_ID` without stopping the bot. To add a plugin, create a
file defining `__NAME__`, `__INFO__` (with `Help`) and `@client.Command(...)` handlers, then list its name in a
category in `plugins/MainHelp.py`. Duplicate command patterns across plugins are detected and shown by `.Health`.
The interface is English only. Keep every plugin's texts in its own `STRINGS` dict inside the plugin file (read with `client.getstrings(STRINGS)["key"]`); only texts shared by many plugins (for example "please wait") live in `functions/data.py`.
