# Changelog

## 3.10.1

- 2026-12-25: Fixed TVQuality failing with an error on a busy server; the current quality is kept and a message is shown

## 3.10.0

- 2026-12-25: New TNT TV plugin: free live Iranian and world TV channels in voice chats, with a panel, search, source switching, own channels and a daily schedule

## 3.9.0

- 2026-12-25: Added API key plugins for ChatGPT, Claude, Gemini Pro, Grok, DeepSeek and Perplexity, with web search, file input, images and voice where the service supports them
- 2026-12-25: Added AI Skills to build new features from saved instructions; the new AIs also work in Summary, Suggest, Secretary and Do

## 3.8.1

- 2026-12-24: Backups now include the full source code of the deployed version in a `source` folder

## 3.8.0

- 2026-12-24: Sign and Channel Sign got saved and random signs, per chat and per channel settings, position, variables, a sign for all channels and signing of old posts
- 2026-12-24: Stories replaces Get Stories and Chat Stories: downloads the whole stories bar, hidden, pinned, archived and linked stories, as albums or zip
- 2026-12-24: Clean Between was rewritten with filters by type, user and text, a count mode and a stop command
- 2026-12-24: QrCode was rewritten with shapes, gradients, logo and photo codes, more code types and reading from stickers, gifs and videos
- 2026-12-24: New Post Comments plugin: comments of a channel post as HTML, JSON, Excel, CSV or TXT, with stats and random winners
- 2026-12-24: Fixed Channel Sign not signing posts after a chat was saved

## 3.7.1

- 2026-12-24: Fixed the Restart Bot button leaving the bot switched off

## 3.7.0

- 2026-12-24: A full backup is sent to the admins by the bot every 6 hours, and /backup sends one at any time
- 2026-12-24: Reply /restore to a backup file to restore it, after a safety backup of the current data

## 3.6.0

- 2026-12-24: Chess was rewritten with a clock, board side, takebacks, draw claims, move list, rematch and blank empty squares
- 2026-12-24: Hokm can be played by 2 players, shows the hand by suit, dims unplayable cards and has Play Again
- 2026-12-24: Fixed the chess board and the football refresh buttons failing with an error

## 3.5.3

- 2026-12-24: Redeploys are faster: a new version no longer reinstalls the system and Python packages

## 3.5.2

- 2026-12-24: The page counter of the panel is back in its old place and style, inside quotation marks

## 3.5.1

- 2026-12-24: The font page of the panel has Previous and Next buttons and no longer shows the font count
- 2026-12-24: The page counter at the bottom of the panel has a new look in every theme

## 3.5.0

- 2026-12-24: New users can take a free trial from the main menu or the store, and admins set its length in Store & Sales
- 2026-12-24: The main panel only shows settings that its buttons can change; command-only entries and list counters were removed
- 2026-12-24: Fixed panel setting and theme buttons not responding after /reload

## 3.4.0

- 2026-12-24: The manager bot has a subscription store with plans, card transfer and wallet payments, gift purchases and automatic discounts
- 2026-12-24: Admins review payments, change wallets and get sales reports, a CSV export and a daily report
- 2026-12-24: Expiry reminders have a Renew button
- 2026-12-24: Export Chat saves messages as a themed HTML page, TXT or JSON
- 2026-12-24: Quote Sticker draws formatting and every message kind, has new themes and PNG output

## 3.3.0

- 2026-12-24: Poll creates polls, public polls, multiple choice polls and quizzes
- 2026-12-24: The manager bot has gift and discount codes, friend invitations with free days and support tickets
- 2026-12-24: Login Alert lists the active devices and reports new logins to the realm
- 2026-12-24: Post Queue publishes channel posts one by one with a chosen time between them
- 2026-12-24: The main panel has switches for Login Alert and Post Queue

## 3.2.0

- 2026-12-24: Tag All mentions group members or admins in batches, with stop, count and sleep settings
- 2026-12-24: Clean Deleted removes deleted accounts from a group
- 2026-12-24: Feed sends new posts of sites with an RSS or Atom feed to any chat
- 2026-12-24: The main panel has switches for Feed and Tag All

## 3.1.1

- 2026-12-24: The ReadMe was rewritten in English as a complete guide with a new style and a full command reference

## 3.1.0

- 2026-12-24: Image Slicer, iMDb, Filter Video, Market Prices, Mega, Video Shot, Number To Word and the server tools are loaded again
- 2026-12-24: Smart Edit was rewritten, it now posts from your own account without a manager bot
- 2026-12-24: The Tron transaction check moved into Wallet Check, and the duplicate Health and Tron Checker plugins were removed
- 2026-12-24: Removed the assets folder, installreqs.py and unused workflows

## 3.0.0

- 2026-12-24: The main panel has new pages with every plugin setting, list sizes and Channel Mirror switches
- 2026-12-24: Snapshot, restore, reset, view and export of the panel cover the new settings, and export is sent to Saved Messages
- 2026-12-24: Repeat All and Reaction All switches in the panel now work
- 2026-12-24: Removed realm topics
- 2026-12-24: Removed the extra Help, Panel and Manage versions

## 2.2.0

- 2026-12-24: In a topic group realm, Anti Delete, Auto Voice, Secretary and alerts each get their own topic
- 2026-12-24: Auto Voice also converts video messages
- 2026-12-24: Topic groups count as groups, so group commands work in them

## 2.1.3

- 2026-12-24: Saved content and reports go to the realm chat of each account (Anti Delete, Auto Voice, Secretary, Suggest, Watch, Price Alert, Capsule, Reminders, Birthdays, Ledger, Cover)
- 2026-12-24: Fixed Timer Save, Auto Join, Auto Leave and Spector sending every account to the global admin realm

## 2.1.2

- 2026-12-24: Texts of Auto Voice, Anti Delete, Secretary, Channel Mirror and Price Alert match the older plugins

## 2.1.1

- 2026-12-24: RULES.md requires plugin texts to follow a similar existing command

## 2.1.0

- 2026-12-24: Auto Voice turns private voice messages into text (`.AutoVoice On`)

## 2.0.2

- 2026-12-24: New README design with its own animation for every section
- 2026-12-24: Workflows back on Python 3.11, matching the Docker image

## 2.0.1

- 2026-12-24: New README design
- 2026-12-24: CLAUDE.md renamed to RULES.md with commit identity, versioning and token saving rules
- 2026-12-24: Docker image back on Python 3.11, because Pillow failed to build on 3.15

## 2.0.0

- 2026-12-24: Python 3.15, and removal of the unused scikit-image package
- 2026-12-24: uvloop event loop across the whole project
- 2026-12-24: AI Secretary, Anti Delete, Channel Mirror and Price Alert
- 2026-12-24: Time Capsule, Reply Suggestions, Word Watch and Wrapped cards
- 2026-12-24: Game coins, leaderboard, daily reward, badges and bets
- 2026-12-24: One text theme for every outgoing message
- 2026-12-23: Chat Summary, Group Guard, Do Assistant, Hokm and Mafia
- 2026-12-23: Voice Chat player and Quote Sticker
- 2026-12-23: Ledger, Prayer Times, Birthdays, Esm Famil and Word Guess
- 2026-12-22: 20+ AI plugins with a shared engine and chat history
- 2026-12-18: To Text, Translate Voice, Subtitle and Dub
- 2026-12-18: Faster, non-blocking core with timeouts and FloodWait handling

## 1.21.0

- 2026-12-13: Previous release. See the git history for older changes.
