# Plugins
Every file in `TNTSelf/plugins/` (and `plugins/games/`) is auto-discovered and imported independently; a failing plugin is
recorded in the registry (`.Health`) and reported to `LOG_GROUP_ID` without stopping the bot. To add a plugin, create a
file defining `__NAME__`, `__INFO__` (with `Help`/`Help_fa`) and `@client.Command(...)` handlers, then list its name in a
category in `plugins/MainHelp.py`. Duplicate command patterns across plugins are detected and shown by `.Health`.
New text should go to `locales/en.json` + `locales/fa.json` and be read with `text(key, language, **vars)`.
