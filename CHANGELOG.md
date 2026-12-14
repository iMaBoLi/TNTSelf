## Unreleased — migration to Kurigram

- The whole framework now runs on [Kurigram](https://github.com/kurigram-org/kurigram) (Pyrogram fork) instead of Telethon: clients (`Clients.py`), event decorators (`events/*`), helpers (`functions/*`), the manager bot (`bot/*`) and a small compatibility layer (`compat.py`: `Button`, `message.edit/respond/reply`, `data_match`, ...) plus a conversation helper (`conversation.py`).
- New `BOT_TOKEN` variable. `BOT_SESSION` is still accepted. Stored Telethon StringSessions (user and bot) are converted to Pyrogram sessions automatically (`sessions.py`); newly installed sessions are saved in the Pyrogram format.
- Only the plugins listed in `TNTSelf/migrated.py` are loaded for now (Info, Len, Ping, SelfMode, ShareMe, Time, Userinfo, DeleteMsg, MainHelp). The other plugins still use the Telethon API and are disabled until they are ported; add them to the list after porting.

## Unreleased — Admin console rewrite

- New `/panel` admin console (`bot/Admin.py`): statistics; paginated/filterable user list with search and export; per-user card (add/remove/set time, ban/unban, message, start/stop/restart self, view sessions, self-DB export, reset, delete); per-self settings browser with one-tap ON/OFF toggles and key view/edit/add/delete.
- Broadcast to any audience, bulk tools (gift time, stop/restart all selfs, purge unverified), bot settings (maintenance mode, registration switch, free trial, support contact, custom prices/welcome text), runtime-managed admins and required channels, database export/backup/upload/restore, system tools (reload, restart, logs, plugins, scheduler, ping, sessions, downloads cleanup), command statistics and an audit log.
- Bans and maintenance mode are enforced for all bot commands and buttons; admins are exempt.
- `bot/Users.py` was folded into the console; offline smoke tests in `tests/test_admin_panel.py`.

## Unreleased — photo/video/game/market rewrites

- Market Prices now also holds the former Currency Price and Crypto Price plugins (those files were removed): SCurrency/SOCurrency with daily change, SConvert, SCrypto (Nobitex with CoinGecko fallback), SCryptoCalc and SPrice search.
- Collage Photo: SCollageGrid and SCollageRound, no more crashes on empty counts, batch message fetch, cleanup in `finally`.
- Combine Photo: aspect-ratio-correct vertical/horizontal combine, dark-background variants, size cap.
- Color Photo: SColorHex duotone, SColorTint, SColorList, more color names.
- Convert Photo: transparency-safe ToJPG/ToPhoto, 512px ToSticker, ToWebP, ToPDF, ToICO.
- Convert Video: real GIF animation, square ToVNote via ffmpeg, ToMP3, ToVoice, ToMute.
- Copy Sticker: title/short-name validation, flood-wait handling, progress and counts, AddSticker, StickerInfo.
- Games (Chess, Doz, 4inARow): player mentions, resign buttons, winning-line highlight, game expiry; Chess adds promotion choice, draw offers, captured pieces, last move and a fixed check message.

## Unreleased — Time manager and plugin rewrites

- Rewrote Manage Time (new engine): per-account interval and order, quiet hours, time zone, flood-wait handling, unchanged-text skipping and original name/bio restore. New commands: TimeStatus, TimeInterval, TimeOrder, TimeQuiet, TimeZone, TimeFont, TimePreview, TimeNow, TimeRestore.
- Name Time / Bio Time: NameNext/BioNext, delete by number, live previews in lists, length checks, 50-item limit. New variables TIME12 and GDATE.
- Video Shot: VShotAt (clock times), VGrid contact sheet, safe ffmpeg quoting, cleanup.
- Wikipedia: language prefix (`fr:Paris`), RWiki random article, WikiOther, disambiguation suggestions, non-blocking.
- Upload Site: real uploaders (File.io, X0.at, Transfer.sh, Catbox, Litterbox, 0x0.st, Dropbox) with automatic fallback, UPSites, SetUPKey Dropbox.
- Unzip: zip-slip protection, password support, size/file limits, UnzipList, UnzipMedia.
- Unsplash: async requests, count/orientation/color options, photographer credits, RUnsplash random photo.
- Tron Checker: correct transaction lookup (fee, time, from/to, TRC20 transfers), address validation, TRC20 balances, TronPrice.
- Trim Media: VTrimAt/ATrimAt with clock times and exact re-encode, copy fallback, music stays music.
- Swirl Photo: reimplemented with Pillow + NumPy (the wand import was broken); optional radius.

## Unreleased — English only

- Removed Persian from the manager bot and all plugins, including the language selection menus and the `DEFAULT_LANGUAGE` setting.
- Deleted `functions/i18n.py`, `TNTSelf/locales/` and `TNTSelf/locals/`; every plugin now keeps its texts in its own `STRINGS` dict (MainHelp, MainPanel and MainManage included).
- Rewrote the manager-bot Help Center (`bot/Help.py`) on top of the current MainHelp API.
- Kept Persian only where it is functional data (Number To Word output, digit fonts, word filters, Persian calendar/price sources).

## 1.21.0 — Plugin suite rebuild

## Upgrade round 3
- Removed the merged stub files InstagramFilter, FilterPhoto, GoldPrice and CoinPrice (replaced by PhotoLab / MarketPrices).
- Help Center: themed home dashboard with recents, paginated plugin pages with breadcrumbs, category pages with one-line descriptions, exact command lookup.
- Control Center: quick-toggle row and category overview on the home page, new "System status" page (uptime, version, plugin registry health), page indicator.
- User Manager: user card (status, badges, bio, common chats, list memberships, note), two tabs (Lists / Tools), card refresh after every action.
- Ping shows a 🟢/🟡/🔴 latency indicator.

## Upgrade round 2
- Football: rewritten on ESPN's public API (FotMob now returns 401). 20 competitions, live scores, standings, last/next 7 days, top scorers/assists, teams, news, match details, owner-guarded buttons, caching and host fallback. New `.SFoot <Code>` and `.SLive`.
- Market Prices (GoldPrice + CoinPrice): full rewrite with daily change %, coin bubbles, world ounce, currency/Bitcoin dashboard, gold funds, `.SGoldCalc`, `.SCoinCalc`, stale-cache fallback.
- Photo Lab (InstagramFilter + FilterPhoto): 97 free filters (+40 new), strength parameter (`.SPVintage 60`), `.SPChain`, `.SPPreview`, `.SPRandom`, image-document support.
- Filter Video: 62 effects, `.SVChain`, `.SVSpeed`, `.SVReverse`, `.SVMute`, `.SVBoost`, `.SVGif`, GIF/round-video input, even-dimension safety.
- Image Slicer: `.SSliceInsta`, `.SSliceSize`, `.SSliceAlbum`, JPEG tiles for huge images, threaded processing.
- Help: favorites, statistics, recent upgrades, inline search (`HelpSearch`).
- Panel: new Presets & Snapshots page (focus/privacy/social/minimal, save/restore/undo), `.PanelStatus`, `.PanelPreset`.
- Manage: block/unblock, quick stats, private user notes (`.MNote`), `.MStatus`.


- Rebuilt MainHelp with a paginated command directory, richer search navigation and bilingual labels.
- Expanded MainPanel with an eleventh Quick Tools page, account status summary and configuration export while preserving existing settings pages.
- Expanded MainManage with profile links, ID display, refresh controls and additional Telegram account metadata.
- Merged InstagramFilter and FilterPhoto into the new PhotoLab plugin, retaining SF and SP command compatibility and adding free creative effects.
- Rebuilt FilterVideo with a safer asynchronous FFmpeg pipeline and additional effects.
- Rebuilt Football around structured FotMob JSON endpoints with league tables, fixtures, daily matches and player leaders.
- Combined GoldPrice and CoinPrice into MarketPrices while preserving SGold and SCoin commands.
- Upgraded ImageSlicer with exact tile counts, grid mode, preview sheets and ZIP export.

## 1.20.2 — Torob cards and inline panel callback fix

- Fixed inline panel callbacks by binding each button to the account that opened the panel; category navigation and setting actions now pass an owner check.
- Expanded Torob results with product photos, Persian/English product names, seller and availability details, category and key specifications, plus direct product links.
- Use Torob's actual `name1`, `name2`, `image_url` and `random_key` response fields; sponsored cards are excluded from organic results.

## 1.20.1 — Docker build speed and MainPanel compile fix

- Ensure the corrected MainPanel source is used by a fresh Railway build.
- Replace pip dependency installation with uv for faster dependency resolution and installation.

# Changelog

## Unreleased — English only

- Removed Persian from the manager bot and all plugins, including the language selection menus and the `DEFAULT_LANGUAGE` setting.
- Deleted `functions/i18n.py`, `TNTSelf/locales/` and `TNTSelf/locals/`; every plugin now keeps its texts in its own `STRINGS` dict (MainHelp, MainPanel and MainManage included).
- Rewrote the manager-bot Help Center (`bot/Help.py`) on top of the current MainHelp API.

## 1.20.0 — Torob, Panel, Help and Manage overhaul

**Fixed**
- Replaced Torob HTML scraping with its JSON product-search endpoint, bounded HTTP timeouts, result formatting, prices and product links.
- Normalized MainPanel callback keyboards to inline-only markup to prevent Telethon's mixed-button error.
- Hardened MainManage list updates and user-info handling.

**Improved**
- Reworked MainManage and aligned its interface language with the active Self account.
- Made Help command strings easy to copy and stopped mixing English plugin descriptions into Persian UI when no Persian translation exists.
- Moved MainPanel, MainHelp and MainManage interface catalogs into `TNTSelf/locals/{farsi,english}/{farsi,english}1.json`.
- Added numbered locale catalog loading and a writer that creates the next numbered chunk when the current JSON reaches its configured size limit.

## 1.18.0 — Foundation upgrade (i18n manager, DB migrations/backup, plugin registry)

**Added**
- `TNTSelf/locales/{en,fa}.json` + `legacy_bot_fa.json`: all manager-bot/Settings texts moved out of code. `TranslationManager` (in `functions/i18n.py`) with fallback language, `{placeholder}` formatting, missing-key tracking, en/fa key + placeholder parity validation, `DEFAULT_LANGUAGE` env, `set_language()` persistence helper. Public API (`text`, `get_language`, `localize_*`) unchanged.
- Database: `TNT_MIGRATIONS` table + versioned, additive migrations (v1 baseline, v2 index on `key`), `schema_version()`, atomic JSON `backup()`, transactional non-destructive `restore()`, path-traversal-safe backup directory (`BACKUP_DIR`).
- `functions/registry.py` plugin registry: per-plugin load status/time/error, duplicate-command detection, runtime error counters (hooked into `load_plugins` and `Command`).
- New plugin `Health` (admins only): `.Health`, `.Health <Plugin>`, `.DBBackup`, `.DBBackups`, `.DBRestore <Name>` — fully bilingual, listed in Help → Setting.
- `tools/inventory.py` + `tools/baseline_inventory.json` (inventory of the original 1.17.0), `tools/smoke_load.py` (imports every plugin offline), `tests/` (15 tests).

**Fixed**
- `Mega.py`: contained a broken verbatim copy of the OcrApi handlers (duplicated `.Ocr`/`.OcrLangs`, referencing an undefined `ocr_file`) while the documented `.DLMega` command was missing. Duplicate removed (the OCR commands still live in `OcrApi.py`), `.DLMega` implemented (link validation, non-blocking download, size limit, temp-dir cleanup). `.SetMega` no longer echoes the password.
- `Quicks.py`: `eval()` on stored/callback-supplied "Sleep" value (code-execution risk) replaced with a bounded numeric parser.

# Changelog

## 1.13.1 — Railway Startup Fixes

- Fix Telethon inline-button construction using its supported public factory, preventing manager-bot plugin import failures.
- Remove an invalid stray token that prevented the MainPanel user plugin from loading.
- Keep the manager bot running when no Self account sessions are configured; account sessions can be added from the manager bot.
- Allow configured administrators to install their first Self account without an existing subscription, and show the install action in their menu.
- Read the application version from the repository VERSION file so stale Railway environment overrides do not mask the deployed version.


## 1.13.0 — Language Preferences and Help Center

- Add separate language preferences for the manager bot and each Self account.
- Add per-user manager-bot language selection and per-account Self language storage, with English as the fallback.
- Add Persian and English language choices to the manager-bot settings menu.
- Keep Ping focused on Telegram API response time and move runtime/account details into the new Info plugin.
- Expand the Help Center with plugin search and category listing, and register Info in the Settings category.

## 1.12.0 — Manager Bot, English UI and Diagnostics

- Rebuild the manager bot interface with consistent menus, callback handling and safer user flows.
- Rewrite Self installation with phone-contact validation, Telegram login codes, 2FA support and clearer error handling.
- Persist newly installed StringSessions in PostgreSQL so they survive Railway restarts; retain optional JSON-file persistence for local deployments.
- Improve account expiry tracking, session reconnection, uninstall cleanup and administrator tools.
- Restrict administrative callbacks and sensitive session/database exports to configured administrators.
- Redact session strings and credentials from database exports and scheduled backups.
- Translate all manager-bot messages, prompts, buttons and status notifications into English.
- Standardize message styling, icons, headings and separators across the manager bot.
- Redesign the Ping plugin with Telegram API response timing, uptime and online status.
- Rename `Usages.py` to `Usage.py` and rebuild it with server resource information, file utilities, network diagnostics and administrator-only execution tools.
- Add Ping and Usage to the Help Center.
- Remove the `tests` directory and update the CI workflow to compile Python modules without a test-suite step.
- Update the README and Railway deployment documentation.

## 1.9.0 — Railway Preparation

- Replace startup flow with asynchronous bot and user-session initialization.
- Remove Redis configuration, adapter and runtime dependency; PostgreSQL is the Railway database.
- Require `DATABASE_URL` on Railway to prevent accidental use of ephemeral SQLite.
- Report plugin import failures, including the exception and traceback, to `LOG_GROUP_ID`.
- Replace fragile private MTProto transfer code with Telethon's supported upload/download API and 512 KiB maximum chunks.
- Harden helper, HTTP, YouTube, news scraper, collage and utility edge cases.
- Add a GitHub Actions workflow for Python syntax compilation.

### Deployment Notes

Set `API_ID`, `API_HASH`, `BOT_SESSION`, `DATABASE_URL` and `LOG_GROUP_ID` in Railway. `SESSIONS_JSON` is optional for initial user sessions; newly installed sessions are stored in PostgreSQL. Attach a Volume at `/data` and set `MAINPATH=/data/downloads/`.
