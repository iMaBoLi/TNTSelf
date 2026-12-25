<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0f172a,50:2563eb,100:22d3ee&height=230&section=header&text=TNT%20Self&fontSize=72&fontColor=ffffff&fontAlignY=38&desc=Your%20Telegram%20account%2C%20supercharged&descSize=20&descAlignY=60&animation=fadeIn" width="100%" alt="TNT Self">

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&size=20&pause=1200&color=22D3EE&center=true&vCenter=true&width=640&lines=A+userbot+with+275+plugins;A+manager+bot+that+installs+your+self;One+dot+command+away+from+everything" alt="TNT Self features">

![version](https://img.shields.io/badge/version-3.10.1-22d3ee?style=for-the-badge&labelColor=0f172a)
![python](https://img.shields.io/badge/python-3.11-3776ab?style=for-the-badge&logo=python&logoColor=white&labelColor=0f172a)
![docker](https://img.shields.io/badge/docker-ready-2496ed?style=for-the-badge&logo=docker&logoColor=white&labelColor=0f172a)
![telegram](https://img.shields.io/badge/telegram-userbot-26a5e4?style=for-the-badge&logo=telegram&logoColor=white&labelColor=0f172a)

[**Overview**](#overview) &nbsp;|&nbsp;
[**How it works**](#how-it-works) &nbsp;|&nbsp;
[**Quick start**](#quick-start) &nbsp;|&nbsp;
[**Configuration**](#configuration) &nbsp;|&nbsp;
[**First steps**](#first-steps) &nbsp;|&nbsp;
[**Recipes**](#recipes) &nbsp;|&nbsp;
[**AI**](#ai-services) &nbsp;|&nbsp;
[**Commands**](#command-reference) &nbsp;|&nbsp;
[**Help**](#troubleshooting)

</div>

---

## Overview

**TNT Self** turns your own Telegram account into a toolbox. A **manager bot** logs your account in, and a **userbot** then runs inside it: type a command starting with a dot in any chat and it does the job right there.

<table>
<tr>
<td width="33%" valign="top">
<h3 align="center">Automate</h3>
<p align="center">AI secretary, auto replies, anti delete, channel mirroring, scheduled reminders, name and bio rotation.</p>
</td>
<td width="33%" valign="top">
<h3 align="center">Create</h3>
<p align="center">Photo lab, collages, quote stickers, background removal, video filters, subtitles and dubbing.</p>
</td>
<td width="33%" valign="top">
<h3 align="center">Download</h3>
<p align="center">YouTube, Instagram, TikTok, X, Spotify, SoundCloud, Aparat, Mega and GitHub.</p>
</td>
</tr>
<tr>
<td valign="top">
<h3 align="center">Moderate</h3>
<p align="center">Captcha guard, link lock, warnings, ban and mute, welcome and goodbye messages.</p>
</td>
<td valign="top">
<h3 align="center">Play</h3>
<p align="center">Hokm, Mafia, Chess, Battleship, Trivia and more, with coins and leaderboards.</p>
</td>
<td valign="top">
<h3 align="center">Track</h3>
<p align="center">Gold, currency and crypto prices, price alerts, expense ledger, budgets and birthdays.</p>
</td>
</tr>
</table>

<div align="center">

| 275 | 1171 | 28 | 17 |
|:---:|:---:|:---:|:---:|
| plugins | commands | AI services | panel themes |

</div>

---

## How it works

```mermaid
flowchart LR
    You([You]) -->|"/start, phone, code"| Bot[Manager bot]
    Bot -->|saves the session| DB[(PostgreSQL or SQLite)]
    DB -->|restores on restart| Self[Userbot on your account]
    You -->|dot commands| Self
    Self --> Plugins[[Plugins]]
    Plugins --> Chats([Your chats])
    Plugins --> Realm([Realm chat: reports and saved content])
    Self <-->|glass buttons| Bot
```

| Piece | Role |
|---|---|
| **Manager bot** | Installs, starts and removes selfs, handles subscriptions and the admin console |
| **Userbot** | Your account, running the plugins |
| **Realm chat** | A private group of yours where deleted messages, alerts, reports and reminders land |
| **Backup channel** | A channel of yours that stores what you `.Save` |

---

## Quick start

![step 1](https://img.shields.io/badge/STEP%201-Collect%20your%20keys-22d3ee?style=flat-square&labelColor=0f172a)

> 1. Get `API_ID` and `API_HASH` from [my.telegram.org](https://my.telegram.org).
> 2. Create a bot with [@BotFather](https://t.me/BotFather) and copy its token.
> 3. In BotFather send `/setinline` for that bot. **Panels and glass buttons do not open without inline mode.**
> 4. Find your numeric Telegram ID (the manager bot shows it with `/id`).

![step 2](https://img.shields.io/badge/STEP%202-Clone%20and%20configure-3b82f6?style=flat-square&labelColor=0f172a)

```bash
git clone https://github.com/iMaBoLi/TNTSelf.git
cd TNTSelf
cp .env.example .env    # then fill it in, see Configuration
```

![step 3](https://img.shields.io/badge/STEP%203-Launch-8b5cf6?style=flat-square&labelColor=0f172a)

<details open>
<summary><b>Docker (recommended)</b></summary>

```bash
docker build -t tntself .
docker run -d --name tntself --env-file .env -v tntself-data:/data tntself
docker logs -f tntself
```

Without `DATABASE_URL`, add `SQLITE_PATH=/data/TNTSELF.db` to `.env` so your data lives on the volume and survives a rebuild.

</details>

<details>
<summary><b>Railway or any Docker host</b></summary>

1. Add a PostgreSQL database and set `DATABASE_URL` (required on Railway).
2. Deploy this repository with its [Dockerfile](Dockerfile).
3. Mount a persistent volume at `/data`.
4. Add your variables. It is a background worker, so no web domain is needed.

</details>

<details>
<summary><b>Plain Python</b></summary>

```bash
python3.11 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
set -a; source .env; set +a        # the app reads real environment variables
python -m TNTSelf
```

Media plugins also need FFmpeg, Chromium, Tesseract and fonts. The [Dockerfile](Dockerfile) lists every package.

</details>

![step 4](https://img.shields.io/badge/STEP%204-Install%20your%20self-ec4899?style=flat-square&labelColor=0f172a)

```mermaid
sequenceDiagram
    participant You
    participant Bot as Manager bot
    You->>Bot: /start
    You->>Bot: Share My Phone Number
    You->>Bot: Install / Start Self
    Bot->>You: Phone login or import a StringSession
    You->>Bot: Login code (and 2FA password if enabled)
    Bot->>You: Self Has Been Installed Successfully
```

Installing needs an active subscription, or your ID listed in `ADMINS`.

---

## Configuration

> [!IMPORTANT]
> `ADMINS`, `REALM`, `BACKFILES` and `CHANNELS` have built-in defaults that belong to the original author. **Set your own values** before running your copy.

**Required**

| Variable | Description |
|---|---|
| `API_ID` | From [my.telegram.org](https://my.telegram.org) |
| `API_HASH` | From [my.telegram.org](https://my.telegram.org) |
| `BOT_TOKEN` | Manager bot token from @BotFather (or `BOT_SESSION`, a bot StringSession) |

**Recommended**

| Variable | Description |
|---|---|
| `ADMINS` | Comma separated administrator IDs |
| `DATABASE_URL` | PostgreSQL URL. SQLite is used without it |
| `REALM` | Default realm / log chat ID |
| `BACKFILES` | Destination for redacted database backups |
| `LOG_GROUP_ID` | Group for startup and runtime errors (default: `REALM`) |

<details>
<summary><b>Optional variables</b></summary>

| Variable | Default | Description |
|---|---|---|
| `CHANNELS` | `TNT_Self` | Required subscription channels |
| `SESSIONS_JSON` | `{}` | Initial user sessions as a JSON object |
| `SQLITE_PATH` | `./TNTSELF.db` | SQLite file location |
| `DB_SSLMODE` | `require` | PostgreSQL SSL mode (`disable` for a local server without SSL) |
| `MAINPATH` | `downloads/` | Download folder (`/data/downloads/` in Docker) |
| `MAX_SIZE` | `1048576000` | Largest media size in bytes |
| `FLOOD_SLEEP_THRESHOLD` | `120` | Longest FloodWait to wait out, in seconds |

</details>

---

## First steps

Send these from **your own account** right after installing:

```bash
.Ping                 # is the userbot alive?
.Help                 # every plugin, by category
.Help search weather  # find a command you half remember
.SetRealm             # send inside your private group: reports go here
.SetBackUp            # send inside your private channel: saved items go here
.Panel                # switch features on and off with buttons
```

> [!TIP]
> Put only yourself in the realm group. Deleted messages, voice transcripts and secretary replies are copied there.

### The control panel

`.Panel` opens a button menu for every switch in the project. Toggle a mode, change list sizes, pick one of 17 themes, or apply a preset.

<div align="center">

<kbd>&nbsp;Focus&nbsp;</kbd> <kbd>&nbsp;Privacy&nbsp;</kbd> <kbd>&nbsp;Social&nbsp;</kbd> <kbd>&nbsp;Minimal&nbsp;</kbd>

<sub>Apply with <code>.PanelPreset &lt;Name&gt;</code>. You can undo it from the panel.</sub>

</div>

---

## Recipes

Ready-made combinations. Green lines are the commands to send.

**Never miss a deleted message**
```diff
+ .AntiDelete On
+ .AntiDeleteMedia On
! Only messages that arrive while it is on can be recovered
```

**Let AI answer while you are away**
```diff
+ .GeminiKey YOUR_FREE_KEY
+ .SecretaryInfo I reply in the evening
+ .Secretary On
```

**Protect a group** (your account must be an admin)
```diff
+ .Guard On
+ .GuardLink On
+ .SetWelcome        (reply to your welcome message)
+ .Welcome On
```

**Watch the market**
```diff
+ .SMarket
+ .AlertAssets
+ .Alert <Asset> <Price>
```

**Copy a channel into yours**
```diff
+ .MirrorAdd <Source> <Target>
+ .MirrorList
```

**Play with friends**
```diff
+ .GMHokm
+ .GMMafia
+ .Daily
+ .CoinTop
```

---

## AI services

Every chat service shares one history: start with one, continue with another. Send `.AiHelp` for the live list, or `.<Service>Help` for a step by step key guide.

| Service | Type | Main command | API key |
|---|---|---|:---:|
| Dream | Image | `.Dream <Prompt>` | Not needed |
| Horde | Chat | `.Horde <Text>` | Not needed |
| Horde Image | Image | `.HordeImg <Prompt>` | Not needed |
| Kilo | Chat | `.Kilo <Text>` | Not needed |
| Mlvoca | Chat | `.Mlv <Text>` | Not needed |
| OVH | Chat | `.OVH <Text>` | Not needed |
| OVH Image | Image | `.OVHImg <Prompt>` | Not needed |
| OVH Speech | Speech To Text | `.OVHStt` | Not needed |
| OVH Vision | Vision | `.OVHSee [Question]` | Not needed |
| Pollinations | Chat | `.Pol <Text>` | Not needed |
| Pollinations Image | Image | `.PolImg <Prompt>` | Not needed |
| Cloudflare | Chat | `.CF <Text>` | Free key |
| Cloudflare Image | Image | `.CFImg <Prompt>` | Free key |
| Cohere | Chat | `.Cohere <Text>` | Free key |
| Gemini | Chat | `.Gemini <Text>` | Free key |
| Groq | Chat | `.Groq <Text>` | Free key |
| Groq Speech | Speech To Text | `.GroqStt` | Free key |
| Mistral | Chat | `.Mistral <Text>` | Free key |
| Nvidia | Chat | `.Nvidia <Text>` | Free key |
| OpenRouter | Chat | `.ORouter <Text>` | Free key |
| SambaNova | Chat | `.Samba <Text>` | Free key |
| ZAI | Chat | `.ZAI <Text>` | Free key |

```bash
.OVH What is the capital of Japan?
.Kilo What is its population?     # continues the same conversation
.AiNew                            # start over
```

---

## Command reference

All **1171 commands** from **275 plugins**. Open a section to browse it. `<Value>` is required, `[Value]` is optional, and `<On-Off>` means type `On` or `Off`. For details on any plugin send `.Help <Name>`.

<details>
<summary><b>Settings and system</b> &nbsp;<sub>16 plugins / 55 commands</sub><br>Help, panel, realm, backups and saved content</summary>
<br>

| Plugin | What it does | Commands |
|---|---|---|
| **Help** | Browse Installed Plugins, Search Commands And Read Usage Guides | `.Help` `.Help <Name>` `.Help search <Query>` `.Help stats` `.Help favs` `.Help categories` |
| **Panel** | Interactive Control Center For Self Settings, Automation, Filters And Appearance | `.Panel` `.PanelPv` `.PanelStatus` `.PanelPreset <Name>` |
| **Manage** | Open The User Management Panel And Inspect Account Information | `.Manage` `.MNote <Text>` `.MList [White\|Black\|Love\|Echo\|MutePv]` `.MNotes` `.MStatus` |
| **Self** | Active Or Deactive Self | `.SelfAll <On-Off>` `.Self <On-Off>` `.Status` |
| **Bot** | Setting Custom Bot For Yourself | `.SetBot <Token>` |
| **Info** | Show Userbot Runtime And Device Information | `.Info` |
| **Ping** | Check Ping And Uptime | `.Ping` |
| **Usage** | Administrator-only Diagnostics For Server Resources, Logs, Files, Network Speed And Trusted Maintenance Commands | `.Usage` `.Logs` `.File <Path>` `.Run <Code>` `.Ls <Path>` `.STest` `.Cat <Path>` `.Sh <Command>` |
| **Privacy** | Manage Every Telegram Privacy Setting From One Panel, With Presets, Backup / Restore And A Text Status | `.Privacy` `.PrivacyStatus` `.PrivSet <Setting> <Everybody\|Contacts\|Nobody>` `.PrivPreset <Max\|Open>` |
| **Login Alert** | See Active Devices And Get Alert Of New Logins | `.Sessions` `.LoginAlert <On-Off>` |
| **Realm** | Setting Your Realm Chat | `.SetRealm` |
| **BackUp** | Setting Your BackUp Channel | `.SetBackUp` |
| **Lists** | Browse, Search, Edit And Export Every List You Saved (With Pages, Per-item Delete And Counts) | `.Lists` `.ListSearch <Text>` `.ListExport <Name>` `.ListCount` |
| **Saved Lists** | Inspect Saved Configuration Lists. Supports Dictionaries And Sequences Safely | `.<Name> list` |
| **Save** | Save Your Contents In Backup Channel | `.Save <Name>` `.Delete <Name>` `.Get <Name>` `.SaveRename <Old>\|<New>` `.SaveSearch <Text>` `.SaveInfo <Name>` `.SaveSend <Name> [Chat]` `.SaveList` `.CleanSaveList` |
| **Similar** | Send Similar Commands Of The Plugin You Used, And Suggest The Right Command When You Mistype One | `.Similar <On-Off>` `.SimilarDelete <Seconds>` `.SimilarChat <On-Off>` `.SimilarSuggest <On-Off>` |

</details>

<details>
<summary><b>Private chats</b> &nbsp;<sub>13 plugins / 45 commands</sub><br>Secretary, anti delete, locks, filters and media saving</summary>
<br>

| Plugin | What it does | Commands |
|---|---|---|
| **MutePv** | Mute Users In Pv | `.MutePv <On-Off>` |
| **Pv Mute** | Manage Users On MutePv List | `.AddMutePv` `.DelMutePv` `.MutePvList` `.CleanMutePvList` |
| **LockPv** | Lock Pv And Block Users In Pv | `.LockPv <On-Off>` |
| **Anti Spam** | Setting Anti Spam For Private Chats And Protection | `.AntiSpamPv <On-Off>` `.AntiSpamWarn <On-Off>` `.SetSpamPvLimit <Limit>` `.SetAntiSpam` `.SetAntiSpamWarn` |
| **Filter Pv** | Filter Words In Pv And Delete | `.AddFilterPv <Word>` `.DelFilterPv <Word>` `.FilterPvList` `.CleanFilterPvList` |
| **Filter Media Pv** | Delete Private Messages By Type ( Text, Media, Photo, Video, Gif, Voice, Music, Sticker, File, Link ) And Block The Sender | `.Panel` |
| **Media Save** | Save All Medias In Your Pv | `.MSave <On-Off>` |
| **Timer Save** | Save Every Timer Media (Photo, Video, Gif, Voice, Music, File, ...) In Realm Chat | `.TSave <On-Off>` |
| **Clean Medias** | Clean Media, Links And System Messages From A Chat | `.Clean<Type>s` `.CleanAll` |
| **Monshi Pv** | Setting Monshi Pv Messages | `.MonshiPv <On-Off>` `.SetMonshiPv` `.GetMonshiPv` |
| **Offline Monshi** | Setting Offline Monshi Messages | `.OfflineMonshi <On-Off>` `.SetOfflineMonshi` `.GetOfflineMonshi` |
| **Secretary** | Setting AI Secretary For Private Chats | `.Secretary <On-Off>` `.SecretaryStyle <Text-Off>` `.SecretaryInfo <Text-Off>` `.SecretaryMode <Offline-Always>` `.SecretaryDelay <Time>` `.SecretaryLimit <Limit>` `.SecretaryWho <All-Contacts>` `.SecretaryIgnore` `.SecretaryMark <On-Off>` `.SecretaryReport <On-Off>` `.SecretaryTest <Text>` `.SecretaryStatus` |
| **Anti Delete** | Setting Anti Delete For Private Chats | `.AntiDelete <On-Off>` `.AntiDeleteMedia <On-Off>` `.AntiDeleteSize <Size>` `.AntiDeleteIgnore` `.AntiDeleteLog` `.AntiDeleteClear` `.AntiDeleteStatus` |

</details>

<details>
<summary><b>Groups and channels</b> &nbsp;<sub>25 plugins / 92 commands</sub><br>Moderation, guard, welcome, mirroring and statistics</summary>
<br>

| Plugin | What it does | Commands |
|---|---|---|
| **Title** | Manage Custom Admin Titles (Ranks) Of Users In Groups: Set, Remove, Inspect And List Them | `.Title <Title>` `.Title <User> <Title>` `.DelTitle [User]` `.TitleInfo [User]` `.Titles` `.TitleAll <Title>` |
| **Chat Info** | Get Information Of Chats | `.CHInfo` `.CHID` `.CHProfile` |
| **Stats** | Get Today Chat Messages Stats | `.CStats` |
| **Search** | Search On Messages In The Chat | `.SR<Type> <Text>` |
| **Ban** | Ban/UnBan Users In Chats | `.Ban` `.UnBan` `.TBan <Time>` |
| **Kick** | Kick Users In Chats | `.Kick` |
| **Mute** | Mute/UnMute Users In Chats | `.Mute` `.UnMute` `.TMute <Time>` |
| **Get Joins** | List Recent Join And Invite Actions From A Chat Admin Log | `.GetJoins` |
| **Get Lefts** | List Recent Leave And Kick Actions From A Chat Admin Log | `.GetLefts` |
| **Get Users** | List Administrators, Recent Members, Bots, Banned And Kicked Users | `.GetAdmins` `.GetRecents` `.GetBots` `.GetBans` `.GetKicks` |
| **Invite VC** | Invite Users To Voice Chat | `.InviteVc` |
| **Slow Mode** | Setting Slow Mode In Chats | `.SetSlow <Time>` `.UnSlow` |
| **Auto Join** | Manage Auto Join To Leaved Chats | `.AutoJoin <On-Off>` |
| **Auto Leave** | Manage Auto Leave To Joined Chats | `.AutoLeave <On-Off>` |
| **Welcome** | Manage Auto Welcome In The Chats | `.Welcome <On-Off>` `.SetWelcome` `.DelWelcome` `.GetWelcome` `.WelcomeList` `.CleanWelcomeList` |
| **GoodBy** | Configure Per-chat Goodbye Templates With Dynamic Placeholders | `.Goodby <On-Off>` `.SetGoodby` `.DelGoodby` `.GetGoodby` `.GoodByList` `.CleanGoodbyList` |
| **Comment** | Manage Auto Comment In The Channel Messages | `.Comment <On-Off>` `.SetComment` `.DelComment` `.GetComment` `.CommentList` `.CleanCommentList` |
| **Channel Sign** | Sign Your Channel Posts: Per Channel, All Channels, Random Signs, Variables And Old Posts | `.ChSign <On-Off>` `.SetChSign <Text>` `.AddChSign <Text>` `.GetChSign` `.DelChSign` `.CopyChSign <ChatID-UserName>` `.SetChSignAll <Text>` `.DelChSignAll` `.ChSignHere <On-Off>` `.ChSignPos <Top-Bottom>` `.ChSignGap <0-5>` `.ChSignFilter <All-Text-Media>` `.ChSignSkip <Word-Off>` `.ChSignNum <Number>` `.ChSignOld <Count>` `.ChSignTest` `.ChSignList` `.CleanChSignList` |
| **Post Comments** | Export The Comments Of A Channel Post As HTML, JSON And Excel, With Stats And Winners | `.Comments <Link>` `.Comments <Link> <Format>` `.Comments <Link> <Count>` `.Comments <Link> word <Text>` `.Comments <Link> here` `.CommentUsers <Link>` `.CommentStats <Link>` `.CommentWinner <Link> <Count>` |
| **Guard** | Group Protection. The Account Must Be An Admin With Delete And Ban Rights | `.Guard <On-Off>` `.GuardLink <On-Off>` `.GuardStatus` `.Warn` `.UnWarn` |
| **Mirror** | Setting Mirror Channels Posts | `.MirrorAdd <Source> [Target]` `.MirrorList` `.MirrorDel <Number-All>` `.MirrorOn <Number>` `.MirrorOff <Number>` `.MirrorInclude <Number> <A\|B-Clear>` `.MirrorExclude <Number> <A\|B-Clear>` `.MirrorTranslate <Number> <Lang-Off>` `.MirrorMode <Number> <Copy-Forward>` `.MirrorMedia <Number> <All-Text-Media>` `.MirrorReplace <Number> <Old => New-Clear>` `.MirrorNoLinks <Number> <On-Off>` `.MirrorFooter <Number> <Text-Off>` `.MirrorLast <Number> <Count>` |
| **Tag All** | Tag The Members Of Groups | `.TagAll <Text>` `.TagAdmins <Text>` `.TagStop` `.SetTagCount <Count>` `.SetTagSleep <Time>` |
| **Clean Deleted** | Clean Deleted Accounts From Groups | `.CleanDeleted` |
| **Poll** | Create Polls And Quizzes | `.Poll <Question> \| <Option> \| <Option>` `.PublicPoll` `.MultiPoll` `.Quiz <Number> <Question> \| <Option> \| <Option>` |
| **Post Queue** | Publish Channel Posts From A Queue | `.SetQueueChat <Target>` `.QueueAdd` `.QueueList` `.DelQueue <Number>` `.CleanQueueList` `.QueueNow` `.Queue <On-Off>` `.SetQueueSleep <Time>` |

</details>

<details>
<summary><b>Message automation</b> &nbsp;<sub>18 plugins / 46 commands</sub><br>Actions, auto edit, translate, reactions and cleanup</summary>
<br>

| Plugin | What it does | Commands |
|---|---|---|
| **Action** | Setting Send Chat Actions | `.Action <On-Off>` `.ActionAll <On-Off>` `.SetAction <Mode>` |
| **Copy Action** | Setting Copy Chat Actions | `.CAction <On-Off>` `.CActionAll <On-Off>` |
| **Edit Modes** | Automatically Restyle Every Text You Send (Bold, Mono, Small Caps, Bubble, Wide, Flip, ...) | `.E<Mode> <On-Off>` `.EModes` `.EPreview <Text>` `.EChat <On-Off>` `.EOnce <Mode> <Text>` |
| **Anti Forward** | Delete Forwarded Messages And Send Without Forward | `.AntiForward <On-Off>` |
| **Anti Edit** | Delete Edited Messages And Send Without Edit | `.AntiEdit <On-Off>` |
| **Auto Edit** | Edit And Add Variables To Messages | `.AutoEdit <On-Off>` |
| **Smart Edit** | Post Messages Whose Variables Are Refreshed Every Minute | `.SmartEdit <On-Off>` `.AddSmartEdit` `.DelSmartEdit` `.SmartEditList` `.CleanSmartEditList` |
| **Auto Delete** | Setting Auto Delete Messages In Chats | `.AutoDelete <On-Off>` `.SetDeleteSleep <Time>` |
| **Auto Translate** | Automatically Translate Every Message You Send (And Edit It In Place) | `.AutoTr <On-Off>` `.SetTrLang <Lang>` `.AutoTrStyle <Replace-Both>` `.AutoTrChat <On-Off>` `.AutoTrStatus` |
| **Get Content** | Fetch A Telegram Post By Public Or Private Message Link, Including Media | `.GetContent <Link>` |
| **Reaction** | Setting Send Chat Reactions To Messages | `.Reaction <On-Off>` `.ReactionAll <On-Off>` `.SetReaction <Mode>` |
| **Repeat** | Setting Repeater And Send Messages Again | `.Repeat <On-Off>` `.RepeatAll <On-Off>` `.NewRepeat <Text>` `.DelRepeat <Text>` `.RepeatList` `.CleanRepeatList` |
| **Replace** | Replace Words In Text | `.SReplace <FWord>,<TWord>` |
| **Emoji** | Add Emoji On Your Text Messages | `.Emoji <On-Off>` `.SetEmoji <Emoji1>-<Emoji2>` |
| **Sign** | Sign Your Messages: Saved Signs, Per Chat Signs, Position, Scope And Variables | `.Sign <On-Off>` `.SetSign <Text>` `.DelSign` `.AddSign <Name> <Text>` `.UseSign <Name>` `.RemSign <Name>` `.SignList` `.ChatSign <Name-Off-Default>` `.SignPos <Top-Bottom>` `.SignGap <0-5>` `.SignScope <All-Private-Group>` `.SignRandom <On-Off>` `.SignMedia <On-Off>` `.SignSkip <Prefix-Off>` `.SignNow` `.SignTest` `.SignInfo` |
| **Poker** | Setting Send Poker Sticker To Pokers | `.Poker <On-Off>` `.PokerAll <On-Off>` |
| **Delete Msg** | Delete Message In Chats | `.Del <Count>` `.Del <Num>` `.Del` |
| **Clean Between** | Clean Messages Between Two Links, By Type, User Or Text | `.CleanB <Msg-Link-1> <Msg-Link-2>` `.CleanB <Link1> <Link2> me` `.CleanB <Link1> <Link2> <Type>` `.CleanB <Link1> <Link2> user <ID-UserName>` `.CleanB <Link1> <Link2> word <Text>` `.CleanB <Link1> <Link2> keeppin` `.CleanB <Link1> <Link2> count` `.StopCleanB` |

</details>

<details>
<summary><b>Account management</b> &nbsp;<sub>13 plugins / 87 commands</sub><br>Lists, auto replies, online status and timers</summary>
<br>

| Plugin | What it does | Commands |
|---|---|---|
| **Quick** | Setting Your Quicks Answers | `.Quick <On-Off>` `.AddQuick '<CMD>' <Answers>` `.AddQuick <CMD>` `.DelQuick <CMD>` `.GetQuick <CMD>` `.EditQuick <CMD>` `.PauseQuick <CMD>` `.QuickCooldown <CMD> <Seconds>` `.QuickHours <CMD> <HH-HH>` `.QuickReact <CMD> <Emoji>` `.QuickExcept <CMD>` `.RenameQuick <Old> => <New>` `.CopyQuick <Old> => <New>` `.TestQuick <Text>` `.SearchQuick <Text>` `.ResetQuickStats` `.QuickStats` `.QuickList` `.ExportQuicks` `.ImportQuicks` `.CleanQuickList` |
| **Spector** | Get Spector Panel For Users | `.Spector` `.SpectorList` `.SpectorOn` `.SpectorOff` `.SpectorClear` `.SpectorPause <On-Off>` |
| **White** | Manage Users On White List | `.AddWhite` `.DelWhite` `.WhiteList` `.CleanWhiteList` |
| **Black** | Manage Users On Black List | `.AddBlack` `.DelBlack` `.BlackList` `.CleanBlackList` |
| **Enemy** | Setting Enemy List And Send Foshs | `.AddEnemy` `.DelEnemy` `.EnemyList` `.CleanEnemyList` `.SetEnemySleep <Time>` `.DelEnemyPms <On-Off>` |
| **MarkRead** | Mark Read Messages In Chats | `.Read <On-Off>` `.ReadMention <On-Off>` `.ReadAll <On-Off>` `.ReadPv <On-Off>` `.ReadGp <On-Off>` `.ReadCh <On-Off>` |
| **Online** | Setting Online Status For Account | `.Online <On-Off>` |
| **Auto** | Setting Send Auto Messages To Chats | `.Auto <On-Off>` `.AddAuto` `.DelAuto` `.AutoList` `.CleanAutoList` `.SetAuto` `.GetAuto` `.SetAutoSleep <Time>` |
| **Love** | Manage Users On Love List And Send Love Message | `.AddLove` `.DelLove` `.LoveList` `.CleanLoveList` `.SetLove` `.DeleteLove` `.GetLove` `.AddLoveTime <Time>` `.DelLoveTime <Time>` `.LoveTimeList` `.CleanLoveTimeList` |
| **Echo** | Setting Echo Users And Send User Messages | `.AddEcho` `.DelEcho` `.SetEcho` `.EchoList` `.CleanEchoList` `.EchoAll <On-Off>` `.SetEchoSleep <Seconds>` |
| **Foshs** | Setting Your Foshs List | `.AddFosh <Text>` `.FoshList` `.CleanFoshList` |
| **Timer** | Manage Saved Timers In Self | `.NewTimer <Name>` `.DelTimer <Name>` `.GetTimer <Name>` `.TimerList` `.CleanTimerList` |
| **Until** | Manage Saved Untils In Self | `.NewUntil <Name>` `.DelUntil <Name>` `.GetUntil <Name>` `.UntilList` `.CleanUntilList` |

</details>

<details>
<summary><b>Your profile</b> &nbsp;<sub>23 plugins / 61 commands</sub><br>Profile, contacts, name and bio rotation, cleanup</summary>
<br>

| Plugin | What it does | Commands |
|---|---|---|
| **My Info** | Get Information Of Your Own Account | `.MyInfo` `.MyId` `.MyName` `.MyBio` `.MyUsername` `.MyPhone` `.MyProfile` `.MyPhotos` `.MyLink` `.MyDC` `.MyStatus` |
| **Share Me** | Share My Account Contact | `.ShareMe` |
| **Edit Profile** | Setting Your Profile Info | `.SetName <Text>` `.SetLName <Text>` `.SetBio <Text>` |
| **Set Profile** | Set Your Profile Photo Or Video | `.SetProfile` |
| **Copy Profile** | Copy Profile Info Of Users | `.CopyProfile` |
| **Random Profile** | Set A Random One Of Your Current Profile Photos As Your Main Profile Photo | `.RandProfile` `.RandProfileMode <On-Off>` `.RandProfileEvery <Minutes>` |
| **Del Profiles** | Delete Profile Photos | `.DelProfile` `.DelProfile <Num>` `.DelProfile -<Count>` |
| **Clean Profiles** | Clean Your Profile Photos | `.CleanProfiles` |
| **Contact** | Create Contact With Name And Phone | `.SContact <Name>:<Phone>` |
| **Del Contacts** | Delete Your Account Contacts | `.DelContacts` `.DelContacts <Name>` |
| **Name Time** | Setting Your Name Times | `.Name <On-Off>` `.NewName <Text>` `.DelName <Text-Number>` `.NameList` `.CleanNameList` `.NameNext` |
| **Bio Time** | Setting Your Bio Times | `.Bio <On-Off>` `.NewBio <Text>` `.DelBio <Text-Number>` `.BioList` `.CleanBioList` `.BioNext` |
| **Manage Time** | Control Center For The Name Time And Bio Time Rotators: Intervals, Order, Quiet Hours, Time Zone, Fonts, Previews And Restore | `.TimeStatus` `.TimeInterval <Name-Bio> <Minutes>` `.TimeOrder <Name-Bio> <Random-Order>` `.TimeQuiet <HH-HH>` `.TimeZone <Zone>` `.TimeFont <Font>` `.TimePreview <Name-Bio>` `.TimeNow <Name-Bio>` `.TimeRestore <Name-Bio-All>` |
| **Random Music** | Setting Random Profile Music On Your Profile | `.RMusic <On-Off>` |
| **My Stickers** | Get List Of Your Stickers | `.MyStickers` |
| **Copy Sticker** | Copy Sticker Set To New Stickers | `.CopySticker <Title>:<SName>` `.AddSticker <SName>` `.StickerInfo` |
| **Clean Stickers** | Clean Recent Saved Stickers | `.CStickers` |
| **Clean Gifs** | Clean Recent Saved Gifs | `.CGifs` |
| **Clean Blocks** | Clean Blocked Users | `.CleanBlocks` |
| **Block Bots** | Block All Bots In Your Account | `.BlockBots` |
| **Left** | Left From All Channels Or Groups | `.LeftChs` `.LeftGps` |
| **Chats Count** | Get Chats Count Of Your Account | `.CCount` |
| **Global Search** | Search Telegram Messages Across Accessible Chats With Media Filters | `.SG<Type> [Text]` |

</details>

<details>
<summary><b>User lookup</b> &nbsp;<sub>6 plugins / 9 commands</sub><br>Information about other users</summary>
<br>

| Plugin | What it does | Commands |
|---|---|---|
| **User Info** | Get Information Of Users | `.UInfo` `.UID` `.UProfile` |
| **Get Profiles** | Retrieve Profile Photos And Profile Videos In Manageable Albums | `.GProfiles` |
| **Stories** | Download Stories Of The Stories Bar, Users, Channels And Links | `.AllStories` `.HiddenStories` `.StoryList` `.Stories <User-Chat>` `.PinStories <User-Chat>` `.ArchiveStories <Chat>` `.Story <Link>` `.StoryType <All-Photo-Video>` `.StoryZip <On-Off>` `.StoryTo <Here-Saved>` `.StopStories` |
| **Common Chats** | List The Groups And Channels You Share With A User | `.UCommon` |
| **User Status** | See Last Seen And Account Flags Of A User | `.UStatus` |
| **User Msgs** | Count How Many Messages A User Sent In A Chat | `.UMsgs` |

</details>

<details>
<summary><b>Tools</b> &nbsp;<sub>44 plugins / 248 commands</sub><br>Translation, speech, OCR, files, finance, reminders and lookups</summary>
<br>

| Plugin | What it does | Commands |
|---|---|---|
| **Calculator** | Interactive Calculator (Decimals, %, Powers, Roots, Trig, Memory, History) With Safe Evaluation | `.Calc` `.Calc <Expression>` `.CalcHist` `.CalcClear` |
| **Text Studio** | Analyze, Clean And Transform Text | `.TextInfo [Text]` `.TextClean` `.TextReverse` `.TextSort` |
| **File Digest** | Inspect A Replied File And Calculate Cryptographic Hashes | `.FileInfo` |
| **Link Preview** | Fetch A Web Page Preview With Title, Description, Canonical URL And Social Metadata | `.LinkInfo <URL>` |
| **Archive** | Zip And Unzip Your Files, With Password Support | `.Zip <Name>` `.ZipPass <Password> <Name>` `.ZipAdd` `.ZipLast <Count> <Name>` `.ZipQueue` `.ZipClean` `.Unzip` `.UnzipPass <Password>` `.UnzipList` `.UnzipGet <Numbers>` `.UnzipMedia` |
| **Translate** | Translate Texts Between 100+ Languages (No Key Needed): Replied Messages, Typed Texts, Several Languages At Once, Language Detection And Round-trip Check | `.TR <Lang> [Text]` `.TR <Lang1,Lang2,...> [Text]` `.TRDetect [Text]` `.TRBack <Lang> [Text]` `.TRSend <Lang> [Text]` `.TRLangs [Search]` |
| **Time** | Show UTC, Local Time-zone And Persian Calendar Date | `.Time` |
| **Convert Date** | Convert Dates Between Gregorian, Persian (Solar Hijri) And Islamic (Hijri) Calendars, Plus Age And Date Math | `.ConvertDate <YYYY/MM/DD>` `.ConvertEnDate <YYYY/MM/DD>` `.ConvertHijri <YYYY/MM/DD>` `.DateDiff <Date1> <Date2>` `.DateAdd <Date> <+-Days>` `.Age <YYYY/MM/DD>` |
| **Unix Time** | Convert A Date And Time To Unix Timestamp And Back | `.ToUnix <Date> <Time>` `.FromUnix <Timestamp>` `.UnixNow` |
| **Fake Data** | Get Fake Addresses And Fake Cards For Testing Websites | `.gfakeaddress` `.gfakeaddress <Count>` `.gfakecard` `.gfakecard <Count>` |
| **Fake Location** | Send A Moving Fake Live Location From A Start Point To A Destination | `.sfakelocation <Chat> <From>-<To>` `.stopfakelocation` `.stopfakelocation <Chat>` |
| **FakeMail** | Create Disposable Email Inboxes On Several Services, Read Mails, Get Verification Codes And Links, Download Attachments And Keep A Local History | `.FakeMail` `.FakeMail <Service> [Username] [Domain]` `.FakeMailServices` `.FakeMailDomains [Service]` `.Mailboxes` `.GetMail <ID/Number/Email>` `.ReadMail <ID/Number/Email> [N]` `.WaitMail <ID/Number/Email> [Seconds]` `.MailCode <ID/Number/Email>` `.MailFile <ID/Number/Email> <N> <A>` `.DelMsg <ID/Number/Email> <N>` `.ExtendMail <ID/Number/Email>` `.ShareMail <ID/Number/Email>` `.MailInfo <ID/Number/Email>` `.MailHistory <ID/Number/Email>` `.MailSearch <ID/Number/Email> <Text>` `.DelMail <ID/Number/Email>` |
| **Shazam** | Recognize Music From Audio / Video / Voice / Links With NO Login Or Key, Then Get Lyrics, Similar Tracks, Download And Charts | `.SShazam` `.ShazamLink <Link>` `.ShazamLyrics [Artist - Title]` `.ShazamSimilar` `.ShazamDown [Artist - Title]` `.ShazamSearch <Text>` `.ShazamTop [CountryCode] [Count]` `.ShazamGenre <Genre> [Count]` `.ShazamHistory` |
| **Speech** | Free Text To Speech (300+ Neural Voices, 70+ Languages). No API Key Needed. Speech To Text Moved To The ToText Plugin | `.TTS <Text> [Options]` `.TTSVoices [Lang/Name]` `.TTSSet <Key> <Value>` `.TTSInfo` `.TTSReset` |
| **Ocr** | Offline OCR (Tesseract): Read Text From Photos, Image Files And PDFs In 100+ Languages, With Automatic Cleanup, Deskew, Confidence Score, Word Boxes And Searchable PDF Output | `.Ocr [Lang] [Options]` `.OcrLang <Lang>` `.OcrLangs` `.OcrInfo` |
| **QrCode** | Create Styled QR Codes (Logo, Photo, Gradient, Wi-Fi, Contact And More) And Read Them | `.SQrCode <Text>` `.RQrCode` `.QrLogo <Text>` `.QrBg <Text>` `.QrFile <Text>` `.QrSticker <Text>` `.QrBatch` `.QrWifi <SSID>\|<Password>\|<WPA-WEP-nopass>` `.QrContact <Name>\|<Phone>\|<Email>\|<Company>` `.QrPhone <Phone>` `.QrSms <Phone>\|<Text>` `.QrMail <Email>\|<Subject>\|<Body>` `.QrGeo <Lat>\|<Long>` `.QrEvent <Title>\|<Start>\|<End>\|<Place>` `.QrTg <UserName>` `.QrColor <FG> <BG>` `.QrGradient <Color1> <Color2>` `.QrStyle <Square-Dots-Rounded-Gapped-VBars-HBars>` `.QrSize <4-30>` `.QrBorder <0-10>` `.QrLevel <L-M-Q-H>` `.QrSettings` `.QrReset` |
| **PDF To Image** | Convert PDF To Images / Text, Get PDF Info, And Build A PDF From Photos | `.PDFToImage [Pages] [DPI]` `.PDFToText [Page]` `.PDFInfo` `.ImageToPDF` `.ImageToPDF <Add-Done-Clear>` |
| **RemoveBg** | Remove Or Replace Photo Backgrounds Offline: Transparent PNG, Solid Color, Blurred Or Custom Background, Sticker Outline, Drop Shadow, Auto Crop And Mask Export | `.RmBg [Options]` `.RmBgColor <Color> [Options]` `.RmBgBlur [Radius] [Options]` `.RmBgImage [Options]` `.SetRmBgBack` `.RmBgOutline [Color] [Width]` `.RmBgMask` |
| **Logo** | Save A Logo / Watermark And Stamp It On Photos And Videos (Size, Position, Opacity) | `.SetLogo` `.GetLogo` `.DelLogo` `.AddLogo` `.QLogo <Size 1-5> <Position 1-9>` `.LogoOpacity <10-100>` `.LogoMargin <0-200>` `.LogoInfo` |
| **Image Slicer** | Photo Slicer: Numbered Grids, Instagram 3-column Profile Grids, Fixed-size Tiles, Optional Gap Trimming, Preview Sheet, ZIP And Album Delivery | `.SSlice <Count>` `.SSliceGrid <Rows>x<Columns>` `.SSliceInsta <Rows>` `.SSliceSize <Width>x<Height>` `.SSliceAlbum <Rows>x<Columns>` |
| **Web Shot** | Capture Screenshots Of Public Websites: Viewport, Full Page, A Single Element Or PDF, With Mobile/Tablet/Dark Modes, Size, Delay And More | `.WebShot <URL> [Options]` `.WebShotFull <URL> [Options]` `.WebShotMobile <URL> [Options]` `.WebShotElement <URL> <CSS Selector>` `.WebShotPDF <URL> [Options]` `.WebShotSet <Key> <Value>` `.WebShotDebug` `.WebShotInfo` `.WebShotReset` |
| **Cover File** | Set A Cover (Thumbnail) For Files, Music And Videos - And Embed Real Cover Art Into MP3/FLAC/M4A Tags | `.SetCover` `.AddCover` `.GetCover` `.DelCover` `.CoverInfo` `.CoverTag <Title>\|<Artist>` |
| **UrlUpload** | Inspect A URL, Follow Safe Redirects, Detect The Real File And Upload It With A Custom Name | `.Upload <Link> <Name>` |
| **Upload Site** | Upload Your Files To Various Upload Sites | `.UPFileio` `.UPX0at` `.UPTransfer` `.UPCatbox` `.UPLitterbox` `.UP0x0` `.UPDropbox` `.UPMega` `.UPAnonFiles` `.UPGoogleDrive` `.UPOneDrive` `.UPWeTransfer` `.UPSites` `.SetUPKey Dropbox <Token>` |
| **Car Price** | Search Iranian Car Market Prices And See The Prices Of Popular Cars | `.CarPrice` `.CarPrice <Search>` |
| **Wallet Check** | Check Balance And Last 10 Transactions Of A Tron Or TON Wallet, Or One Tron Transaction | `.TronWallet <Address>` `.TronTokenTxs <Address>` `.CTron <Hash>` `.TonWallet <Address>` |
| **Len** | Get Length Of Characters In Message | `.GetLen` |
| **Notes** | Keep Quick Personal Notes In Self, Add, Read, Search, Pin And Delete Them | `.NoteAdd <Text>` `.Notes [Word]` `.Note <Num>` `.NotePin <Num>` `.NoteDel <Num>` `.NoteClear` |
| **Todo** | Keep A Simple To-Do List In Self, Add Tasks, Tick Them Off And See What Is Left | `.TodoAdd <Text>` `.Todo` `.TodoDone <Num>` `.TodoDel <Num>` `.TodoClean` `.TodoClear` |
| **Encode** | Encode And Decode Text With Base64, Base32, Hex, Binary, URL, HTML, Morse, ROT13 And More | `.Enc <Type> <Text>` `.Dec <Type> <Text>` `.EncTypes` |
| **Net Tools** | Look Up An IP Or Domain, Read DNS Records, Check An SSL Certificate And Test If A Port Is Open | `.IpInfo [IP/Domain]` `.Dns <Domain> [Type]` `.SslInfo <Domain>` `.Port <Host> <Port>` |
| **Url Tools** | Shorten Long Links, Open Short Links To See Where They Go And Clean Tracking Parts From A Link | `.Short <Link> [Alias]` `.Unshort <Link>` `.CleanUrl <Link>` |
| **Define** | Get The Meaning, Pronunciation, Examples And Synonyms Of An English Word | `.Define <Word>` `.Synonyms <Word>` |
| **Unit** | Convert Length, Weight, Volume, Area, Speed, Data Size, Time And Temperature Units | `.Unit <Num> <From> <To>` `.Units` |
| **Remind** | Set Reminders That Telegram Itself Sends To Your Realm Chat At The Right Time, Even If Self Is Offline | `.Remind <Time> <Text>` `.Reminders` |
| **Watch** | Get The Message Link Whenever A Word Appears In Your Chats | `.Watch <Word>` `.UnWatch <Number/Word/All>` `.Watches` `.WatchOn / .WatchOff` `.WatchExclude <Word/Clear>` `.WatchIgnore` `.WatchScope <All/Groups/Channels/Private>` `.WatchDest <Bot/Realm/Here>` `.WatchWhole <On/Off>` `.WatchQuiet <00-08/Off>` `.WatchCooldown <Seconds>` `.WatchLog` `.WatchFind <Word>` |
| **Capsule** | Lock A Message Or File And Open It Months Or Years Later | `.Capsule <Time> [Text]` `.CapsuleMe <Time> [Text]` `.Capsules [Here]` `.CapsuleDelay <Number> <Time>` `.CapsuleRepeat <Number> <Yearly/Monthly/Weekly/Off>` `.CapsuleOpen <Number>` `.CapsuleDel <Number/All>` |
| **Price Alert** | Setting Price Alerts For Dollar, Gold, Coins And Crypto | `.Alert <Asset> <Price>` `.Alerts` `.AlertDel <Number-All>` `.AlertRepeat <Number> <On-Off>` `.AlertPrice <Asset>` `.AlertAssets` `.AlertDest <Bot-Realm-Here>` `.AlertReport <Hours-Off>` |
| **To Text** | One Command To Extract The Text Of Any Video, Music Or Voice Message (Free, No API Key). Long Media Is Split Automatically | `.ToText [Lang] [Options]` `.ToTextLang <Lang>` `.ToTextLangs` |
| **Auto Voice** | Setting Auto Voice And Video Message To Text For Private Chats | `.AutoVoice <On-Off>` `.AutoVoiceReply <On-Off>` `.AutoVoiceIgnore` `.AutoVoiceStatus` |
| **Translate Voice** | Convert A Voice / Audio / Video Message To Text And Translate It In One Step (Free, No API Key). Builds On The Speech Plugin | `.TVoice [Target] [Source] [Options]` `.TVoiceLang <Lang>` |
| **Ledger** | Track Your Expenses, Incomes, Debts And Split Group Costs | `.Expense <Amount> <Category> <Note>` `.Income <Amount> <Category> <Note>` `.Ledger <Today\|Week\|Month\|Year\|1405/09>` `.LedgerList <Count>` `.LedgerDel <ID>` `.Budget <Amount> <Category>` `.LedgerExport` `.LedgerClean` `.Lend <Name> <Amount> <Note>` `.Borrow <Name> <Amount> <Note>` `.Debts` `.Settle <Name> <Amount>` `.Dong <Total> <Name1> <Name2> ...` `.Dong` |
| **Birthdays** | Remember Birthdays And Occasions And Congratulate Automatically | `.AddBirthday <Date> <Name>` `.DelBirthday <ID>` `.Birthdays <Count>` `.BirthdayToday` `.BirthdayInfo <ID>` `.BirthdayMonth <1-12>` `.BirthdayAuto <ID> <On-Off>` `.BirthdayChat <ID> <On-Off>` `.BirthdayMsg <Text>` `.BirthdayTime <HH:MM>` `.BirthdayRemind <Days>` `.BirthdayTest <ID>` |
| **Prayer Times** | Get Prayer Times, Sahar And Iftar, Qibla And Automatic Reminders | `.Azan <City>` `.AzanSet <City>` `.AzanTomorrow <City>` `.AzanWeek <City>` `.Sahar <City>` `.Qibla <City>` `.AzanAlert <On-Off>` `.AzanBefore <Minutes>` `.AzanPick <Fajr Sunrise Dhuhr Asr Maghrib Isha>` `.AzanStatus` |

</details>

<details>
<summary><b>Online services and downloaders</b> &nbsp;<sub>26 plugins / 174 commands</sub><br>Video and music sites, search, news, markets and weather</summary>
<br>

| Plugin | What it does | Commands |
|---|---|---|
| **Voice Chat** | Play Music And Video In Voice Chats ( YouTube, Links, Telegram Media ) | `.Play <query/link/reply>` `.VPlay <query/link/reply>` `.APlay <query/link/reply>` `.PlayForce <query/link/reply>` `.Video <on/off>` `.VQuality <360/480/720>` `.PlaySearch <query>` `.PlayPick <number>` `.PlayLast <count>` `.PlayFrom <@channel> <count>` `.Player` `.Skip <count>` `.Previous` `.Jump <number>` `.Pause` `.Resume` `.Stop` `.VcMute` `.VcUnmute` `.Volume <1-200>` `.Seek <mm:ss>` `.Forward <seconds>` `.Rewind <seconds>` `.Replay` `.Loop <off/one/all/number>` `.Shuffle` `.AutoPlay <on/off>` `.Queue` `.Now` `.History` `.RemoveQ <number>` `.MoveQ <from> <to>` `.ClearQ` `.Effect <name/off>` `.Sleep <minutes>` `.Grab` `.VcTitle <text>` `.Fav` `.FavList` `.FavPlay <number>` `.FavDel <number>` `.PlSave <name>` `.PlLoad <name>` `.PlList` `.PlDel <name>` `.PlayPublic <on/off>` `.VoteSkip` |
| **Music** | Search Music And Artists, See Song Info And Lyrics, Download Tagged MP3 Files | `.Music <text>` `.MArtist <name>` `.MAlbum <name>` `.MInfo [text]` `.MLyrics [text]` `.MDown <text or Deezer link>` `.MPreview <text>` `.MTop` `.MFav` `.MHistory` `.MQuality <128\|192\|320>` |
| **Youtube** | Download And Search On Youtube (No Cookie Needed) | `.YtSearch <Text>` `.YtDown <Link>` `.YtAudio <Link Or Text>` `.YtVideo <Link Or Text>` `.YtThumb <Link>` `.YtInfo <Link>` `.YtPlaylist <Link> [Count] [A\|V]` `.YtChannel <Link\|@Name>` `.YtClip <Link> <Start> <End> [A]` `.YtSub <Link> [Lang]` `.YtChapters <Link>` `.YtComments <Link>` `.YtShorts <Link>` |
| **Instagram** | Download Any Public Instagram Content (Posts, Reels, IGTV, Carousels, Profile Pictures, Latest Posts) WITHOUT Logging In. Stories/Highlights Need An Optional Session | `.IN <Link\|Username>` `.INPost <Link>` `.INStory <Link\|Username>` `.INHigh <Link>` `.INUser <Username>` `.INPic <Username>` `.INPosts <Username> [Count]` `.INAudio <Link>` `.INCaption <Link>` `.INThumb <Link>` `.INLogin <SesID>` `.INLogout` |
| **X Download** | Download X (Twitter) And Facebook Posts With Full Information And A Glass Button Panel For Video Quality, Audio, Photos And More | `.XDown <Link>` `.XAll <Link>` `.XInfo <Link>` `.XText <Link>` `.XAudio <Link>` `.XPhotos <Link>` `.XUser <Username>` |
| **TikTok** | Download TikTok Videos Without Watermark, Slideshow Photos, Sounds And Covers, And Browse Users, Posts, Comments, Search And Trends, With A Glass Button Panel | `.TtDown <Link>` `.TtNow <Link>` `.TtAudio <Link>` `.TtCover <Link>` `.TtInfo <Link>` `.TtUser <Username>` `.TtPosts <Username> [Count]` `.TtSearch <Text> [Count]` `.TtComments <Link> [Count]` `.TtTrend [Region]` |
| **Aparat** | Search Aparat, Inspect Video Details And Download Available Qualities | `.SAparat <Text>` `.GAparat <Link>` `.DAparat <Link>` |
| **SoundCloud** | Search And Download Anything From SoundCloud (Tracks, Playlists, Artists' Tracks, Covers) With NO Login Or Key | `.SC <Link\|Text>` `.SCDown <Link\|Text>` `.SCSearch <Query>` `.SCTrack <Link>` `.SCUser <Link\|Name>` `.SCTracks <Link\|Name> [Count]` `.SCSet <Link> [Count]` `.SCCover <Link>` `.SCTop <Query> [Count]` `.SCRelated <Link>` |
| **Spotify** | Manage And Download Spotify Medias | `.SetSpotifyKey <clientid>\|<clientsecret>` `.SPSearch <query>` `.SPTrack <trackid>` `.SPUser <userid>` |
| **Mega** | Download And Upload Files In Mega.nz Site | `.SetMega <Email>:<Password>` `.DLMega <Link>` |
| **Github** | Search GitHub Repositories, Inspect Repositories/Users And Download Source Archives | `.GitSearch <Query>` `.GitRepo <Owner/Repo>` `.GitUser <Username>` `.GitDown <Owner/Repo or Link>` `.GitDown <Owner/Repo> <Branch>` |
| **iMDb** | Search IMDb Titles And Show Detailed Movie Or TV Information | `.SiMDb <Query>` `.iMDb <Title ID>` |
| **Google Search** | Search The Web And Return Clickable Results With Concise Descriptions | `.SGoogle <Text>` |
| **Google Play** | Search Play Store Apps And Inspect App Metadata, Ratings, Installs And Screenshots | `.GPSearch <Name>` `.GPInfo <App-ID>` |
| **Football** | Football Center: Live Scores, Standings, Fixtures, Results, Top Scorers, Match Details And News For 20+ Competitions | `.SFoot` `.SFoot <Code>` `.SLive` |
| **News** | Get Iran News | `.GNews` |
| **Feed** | Get New Posts Of Sites With RSS Feed | `.AddFeed <Url> [Target]` `.DelFeed <Number>` `.FeedList` `.CleanFeedList` `.Feed <On-Off>` `.SetFeedSleep <Time>` `.FeedLast <Number>` |
| **Market Prices** | Iranian Gold, Coin, Silver, Currency And Crypto Market From TGJU, With Changes, Bubbles And Calculators | `.SMarket` `.SGold` `.SCoin` `.SGoldFunds` `.SGoldCalc <Grams> [Carat]` `.SCoinCalc <Count> <Type>` `.SCurrency` `.SOCurrency` `.SConvert <Amount> <From> <To>` `.SCrypto` `.SCrypto <Crypto>` `.SCryptoCalc <Amount> <Crypto>` `.SPrice <Name>` |
| **Digikala** | Search Digikala With Prices, Discounts, Ratings, Sellers, Photos And Full Specifications, All In One Message | `.SDigi <Query> [options]` `.DigiInfo <ID or link>` |
| **Torob** | Search Torob Products With Photos, Prices, Seller Details And Direct Links | `.STorob <Query>` |
| **Pinterest** | Search And Download Images From Pinterest | `.SPin <query>` |
| **Unsplash** | Search And Download Images From Unsplash | `.SetUnsplashKey <Key>` `.SUnsplash <query>` `.SUnsplashPng <query>` `.RUnsplash <query>` |
| **Pixabay** | Search And Download Images And Videos From Pixabay | `.SetPixabayKey <Key>` `.SPix <query>` `.SPixPng <query>` `.SVPix <query>` |
| **Weather** | Show Current Weather And A Three-day Forecast For A City | `.SWeather <Country/City>` |
| **Country Info** | Get Information About Country | `.SCountry <Name>` |
| **Wallpaper** | Search High Quality Wallpapers And Photos From Many Free Sources | `.Wall <text>` `.WallPhone <text>` `.WallDesk <text>` `.WallGet <1-10> <text>` `.WallRandom [text]` `.WallDaily` `.WallFav [number]` |

</details>

<details>
<summary><b>Media studio</b> &nbsp;<sub>25 plugins / 72 commands</sub><br>Photo, video and audio editing</summary>
<br>

| Plugin | What it does | Commands |
|---|---|---|
| **Quote Sticker** | Make A Stylish Quote Sticker From A Message ( All Languages And Emojis ) | `.Q` `.Q <theme>` `.Q <theme> <count>` `.Q png` `.QTheme <theme>` `.QList` |
| **Export Chat** | Save Messages As A Themed, Searchable HTML Page ( 12 Themes, All Languages And Emojis ), Or As TXT / JSON | `.ExportChat [Count] [Theme] [html-txt-json] [media]` `.SetExportTheme <Theme>` `.ExportThemes` |
| **Convert Video** | Convert Video And Gif Formats | `.ToVideo` `.ToVNote` `.ToGif` `.ToMP3` `.ToVoice` `.ToMute` |
| **Gif Text** | Add Text On Telegram Gifs With Glass Buttons For Size, Position And Color | `.GifText <Text>` |
| **Convert Photo** | Convert Your Photo Formats | `.ToPhoto` `.ToSticker` `.ToJPG` `.ToPNG` `.ToWebP` `.ToPDF` `.ToICO` |
| **Photo Lab** | Unified Photo Lab: Glass-button Panel Plus Text Commands For Instagram Presets, Classic And Creative Effects With Adjustable Strength, Chains, Preview Sheet And Random Mode | `.SPLab` `.SP<Filter> [Strength]` `.SF<Filter> [Strength]` `.SPFilters` `.SPPreview [Group]` `.SPRandom` `.SPChain <A>+<B>+<C>` |
| **Filter Video** | Video Studio: 60+ FFmpeg Effects, Speed, Reverse, Mute, Audio Boost, GIF Export And Filter Chains. Works On Videos, GIFs And Round Videos | `.SV<Filter>` `.SVChain <A>+<B>` `.SVSpeed <Factor>` `.SVReverse` `.SVMute` `.SVBoost` `.SVGif` `.SVFilters` |
| **Collage Studio** | Professional Photo Collage Maker With A Glass-button Panel: 9 Layouts, Backgrounds, Gaps, Rounded Corners, Borders, Shadows And More | `.SCollage [Count] [Layout] [Options]` `.SCollageLayouts` |
| **Combine Photo** | Create Combine Photo For Your Photos | `.SCVer <Count>` `.SCHor <Count>` `.SCVerDark <Count>` `.SCHorDark <Count>` |
| **ReSize Photo** | ReSize And Setting Size For Your Photos | `.SSize <Width>-<Height>` |
| **Color Photo** | Add Color Filters To Photo | `.SColor <Color>` `.SColor2 <Color>` `.SColorHex <Hex> <Hex2>` `.SColorTint <Color> <Strength>` `.SColorList` |
| **Flip Photo** | Flip Vertically\|Horizontally Photos | `.SVFlip` `.SHFlip` |
| **Invert Photo** | Invert Colors For Your Photo | `.SInvert` |
| **Dot Photo** | Convert Photos To Halftone Dot Art With Glass Buttons For Size, Shape, Angle, Contrast, Colors And More | `.SDots [Options]` |
| **Round Photo** | Cut Photos Into Circles, Hearts, Stars And More Shapes With Glass Buttons For Border, Shadow, Background, Zoom And Output | `.RPhoto [Shape]` |
| **Swirl Photo** | Swirl, Pinch, Bulge Or Ripple Your Photo With A Glass Button Panel For Mode, Strength, Radius, Center, Falloff, Quality And Output | `.Swirl [Num]` `.SwirlR <Num> <Radius>` `.SwirlNow [Num] [Radius]` |
| **Rotater** | Rotate Your Photo And Videos | `.SRotate <Num>` |
| **Trim Video** | Trim Your Videos | `.VTrim <Start>-<End>` `.VTrimAt <Start>-<End>` |
| **Trim Audio** | Trim Your Musics | `.ATrim <Start>-<End>` `.ATrimAt <Start>-<End>` |
| **Edit Duration** | Edit Duration Of Music And Videos | `.SDuration <Time>` |
| **Music Info** | Edit Title And Performer For Music | `.SMInfo <Title>:<Name>` |
| **Extract Audio** | Extract Audio From Video | `.ExAudio` |
| **Video Shot** | Take Screen Shot From Your Videos | `.VShot <Time>` `.VShotAt <Time>` `.VShot -<Count>` `.VGrid <Count>` |
| **Subtitle** | Burn Subtitles Under A Video For Free: Speech Is Recognised Automatically, Optionally Translated, And Styled With A Glass Button Panel (Themes, Size, Position, Languages) | `.Sub [Lang]` |
| **Dub** | Dub A Video, Music Or Voice Message Into Another Language For Free: Speech Is Recognised, Translated And Spoken Again With A Neural Voice, Matched To The Original Timing | `.Dub <Lang> [Options]` `.DubLang <Lang>` |

</details>

<details>
<summary><b>AI assistants</b> &nbsp;<sub>11 plugins / 97 commands</sub><br>Famous AIs with your API key, skills, shared history, summaries, reply suggestions, plain-language orders</summary>
<br>

| Plugin | What it does | Commands |
|---|---|---|
| **AI Hub** | Use All AI Services With A Shared Conversation History | `.AiHelp` `.AiNew` `.AiChats` `.AiOpen <Number>` `.AiDel <Number>` `.AiExport` |
| **Summary** | Summarise The Latest Messages Of A Chat With AI | `.Summary [Count]` `.SummaryAi <Service>` |
| **Suggest** | AI Reply Suggestions For Any Message | `.Suggest [Tone] [Hint]` `.Pick <1-3>` `.SuggestMore` `.Rewrite <Tone> [Text]` `.SuggestShow <Realm-Here>` `.SuggestContext <0-30>` `.SuggestLang <Auto/Fa/En>` `.SuggestEmoji <On/Off>` `.SuggestStyle <Text/Off>` `.SuggestStatus` |
| **Do Assistant** | Give Orders In Plain Language; AI Picks The Right Command | `.Do <Request>` `.DoOk` |
| **AI ChatGPT** | OpenAI Chat, Web Search, Photos, PDF, Images And Speech To Text | `.GPT <Text>` `.GPTRole <Text-Off>` `.GPTSkill <Name> <Text>` `.GPTStatus` `.GPTWeb <Text>` `.GPTImg <Prompt>` `.GPTImgModel <Name-Auto>` `.GPTText` `.GPTHelp` `.GPTKey <Key>` `.GPTDelKey` `.GPTModels` `.GPTModel <Number/Name>` |
| **AI Claude** | Anthropic Claude With Web Search, Photos And PDF | `.Claude <Text>` `.ClaudeRole <Text-Off>` `.ClaudeSkill <Name> <Text>` `.ClaudeStatus` `.ClaudeWeb <Text>` `.ClaudeHelp` `.ClaudeKey <Key>` `.ClaudeDelKey` `.ClaudeModels` `.ClaudeModel <Number/Name>` |
| **AI Gemini Pro** | Google Search, Files, Voice, Video, Images And Text To Voice | `.Gem <Text>` `.GemRole <Text-Off>` `.GemSkill <Name> <Text>` `.GemStatus` `.GemWeb <Text>` `.GemImg <Prompt>` `.GemImgModel <Name-Auto>` `.GemSay <Text>` `.GemVoice <Name>` `.GemHelp` `.GemKey <Key>` `.GemDelKey` `.GemModels` `.GemModel <Number/Name>` |
| **AI Grok** | xAI Grok With Web And X Search, Images And Voice | `.Grok <Text>` `.GrokRole <Text-Off>` `.GrokSkill <Name> <Text>` `.GrokStatus` `.GrokWeb <Text>` `.GrokX <Text>` `.GrokImg <Prompt>` `.GrokImgModel <Name-Auto>` `.GrokSay <Text>` `.GrokVoice <Name>` `.GrokHelp` `.GrokKey <Key>` `.GrokDelKey` `.GrokModels` `.GrokModel <Number/Name>` |
| **AI DeepSeek** | DeepSeek Chat With Deep Thinking And Balance | `.DeepSeek <Text>` `.DeepSeekRole <Text-Off>` `.DeepSeekSkill <Name> <Text>` `.DeepSeekStatus` `.DeepSeekThink <On-Off>` `.DeepSeekBalance` `.DeepSeekHelp` `.DeepSeekKey <Key>` `.DeepSeekDelKey` `.DeepSeekModels` `.DeepSeekModel <Number/Name>` |
| **AI Perplexity** | Web Answers With Sources And Deep Research | `.Pplx <Text>` `.PplxRole <Text-Off>` `.PplxSkill <Name> <Text>` `.PplxStatus` `.PplxDeep <Text>` `.PplxHelp` `.PplxKey <Key>` `.PplxDelKey` `.PplxModels` `.PplxModel <Number/Name>` |
| **AI Skills** | Build Your Own AI Features With Saved Instructions | `.Skill <Name> <Text>` `.SkillAdd <Name> <Instruction>` `.SkillDel <Name>` `.SkillList` |

</details>

<details>
<summary><b>Games</b> &nbsp;<sub>24 plugins / 36 commands</sub><br>Glass-button games for groups and chats</summary>
<br>

| Game | Commands |
|---|---|
| **Doz** | `.GMDoz` |
| **Chess** | `.GMChess` |
| **4inARow** | `.GM4inARow` |
| **RPS** | `.GMRPS` |
| **Dice Duel** | `.GMDice` |
| **Emojis** | `.SE<Emoji>` |
| **Nim** | `.GMNim` |
| **Math Race** | `.GMMath` |
| **Memory Match** | `.GMMemory` |
| **Mines Duel** | `.GMMines` |
| **Pig Dice** | `.GMPig` |
| **Tug Of War** | `.GMTug` |
| **Hangman Duel** | `.GMHang` |
| **Blackjack Duel** | `.GMBlackjack` |
| **Battleship Duel** | `.GMBattle` |
| **Bomb Pass** | `.GMBomb` |
| **Higher Or Lower** | `.GMHigher` |
| **Trivia Quiz** | `.GMTrivia` |
| **Esm Famil** | `.GMEsm` `.EsmTop` |
| **Word Guess** | `.GMWord` `.WordTop` |
| **Hokm** | `.GMHokm` `.HokmTop` |
| **Mafia** | `.GMMafia` |
| **Coins** | `.Coins` `.CoinTop [Wins/Streak/Group]` `.Daily` `.Gift <Amount> [User]` `.Shop` `.Badge <Number>` `.CoinFlip <Amount> <Heads/Tails>` `.Spin` `.CoinLog` `.GMBank` |
| **Dots And Boxes** | `.GMDots` |

</details>

<details>
<summary><b>Fun</b> &nbsp;<sub>7 plugins / 17 commands</sub><br>Wrapped cards, Wikipedia, poems and more</summary>
<br>

| Plugin | What it does | Commands |
|---|---|---|
| **Wrapped** | The Year Of A Chat As A Beautiful Card | `.Wrapped [Week/Month/Year/Days]` `.WrappedMe [Period]` `.WrappedText [Period]` `.WrappedFull [Period]` `.WrappedTheme [Name]` |
| **Wikipedia** | Search And Read Wikipedia Articles In Any Language | `.Wiki <Query>` `.WikiSearch <Query>` `.WikiRandom [Lang]` `.WikiLangs` |
| **Poem** | Get Random Poem | `.SPoem` |
| **Bank Card** | Store A Card In The Account Database And Reveal It Only On Request | `.SetCard '<Number>' <Name>` `.Card` `.CardFull` `.DelCard` |
| **Fake Contact** | Generate A Standards-compliant VCF Contact File From A Phone-number Sequence | `.FContact <Count>:<Phone>` |
| **Number To Word** | Convert Number To Word | `.ToWord <Number>` |
| **Password** | Generate Strong Passwords With Configurable Length, Count And Character Sets | `.GenPass [Count] [Length] [Options]` |

</details>

<details>
<summary><b>More</b> &nbsp;<sub>2 plugins / 22 commands</sub><br>Everything else</summary>
<br>

| Plugin | What it does | Commands |
|---|---|---|
| **Mobile** | Mobile Phone Prices, Full Specifications, Comparison, Photos And Price Alerts | `.Phone <Name>` `.PhoneSpecs <Name>` `.PhoneSpec <Name> / <Section>` `.PhoneSearch <Name>` `.PhonePrice <Name>` `.PhoneTorob <Name>` `.PhoneBudget <Max> or <Min-Max>` `.PhoneBrand <Brand>` `.PhoneNew` `.PhoneCompare <Name1> vs <Name2>` `.PhonePhoto <Name>` `.PhoneAlert <Name> / <Million>` `.PhoneAlerts` `.DelPhoneAlert <Number>` |
| **PC Builder** | PC Parts Introduction, Compatible Parts, Step By Step Assembly And Live Prices | `.PCBuild` `.PCAuto <game\|render\|office\|stream> [low\|mid\|high]` `.PCParts <cpu\|board\|ram\|gpu\|ssd\|psu\|cooler\|case>` `.PCPart <Name>` `.PCMatch <Name>` `.PCCheck <Part1> + <Part2> + ...` `.PCPrice <Name>` `.PCLearn <cpu\|board\|ram\|gpu\|ssd\|psu\|cooler\|case\|assemble>` |

</details>


---

## Template variables

Use these inside your saved messages (welcome, secretary, auto message, names and bios). Which ones are available depends on the command; `.Help <Name>` shows them.

<details>
<summary><b>Show all variables</b></summary>
<br>

| Variable | Replaced with |
|---|---|
| `TIME` | Time String ( Ex: 23:59 ) |
| `TIME12` | 12-Hour Time String ( Ex: 11:59 PM ) |
| `DATE` | Date String ( Ex: 2222/22/22 ) |
| `GDATE` | Gregorian Date String ( Ex: 2025/12/31 ) |
| `DAY` | Day Name |
| `MONTH` | Month Name |
| `PART` | Day Part |
| `HEART` | Random Heart ( Ex: a heart ) |
| `RANDOM{ITEMS}` | Random Item From Items |
| `RANDNUM{FNum-SNum}` | Random Numbers From Ranges |
| `FULLNAME` | First Name Of User |
| `MENTION` | Mention Of User |
| `USERNAME` | Username Of User |
| `CHATTITLE` | Chat Title |
| `CHATMEN` | Mention Of Chat |
| `CHATUSERNAME` | Chat Username |
| `USERSCOUNT` | Chat Members Count |
| `WARNS` | User Warns ( Only For : - AntiSpam Pv - ) |

</details>

---

## Manager bot

<table>
<tr>
<th width="50%">Everyone</th>
<th width="50%">Admins only</th>
</tr>
<tr>
<td valign="top">

| Command | Action |
|---|---|
| `/start` | Main menu |
| `/setting` | Personal settings and time zone |
| `/commands` | Command center |
| `/id` | Show your Telegram ID |
| `/redeem <code>` | Use a gift or discount code |

</td>
<td valign="top">

| Command | Action |
|---|---|
| `/panel` | Admin console |
| `/backup` | Send a full backup now, with the deployed source code (also sent to the admins every 6 hours) |
| `/restore` | Reply to a backup file to restore it |
| `/user [id]` | Manage one user |
| `/reload` | Reload plugins |

</td>
</tr>
</table>

**Shop and support buttons**

- **Store:** set your card and plans in **Store & Sales**. Users buy or renew with a card transfer receipt (you approve it) or their wallet, for themselves or as a gift code. Saved discount codes apply to the price.
- **Free trial:** set its length in **Store & Sales**. Each account can take it once.
- **Sales reports:** money received, plans sold and top buyers per day, week, month or year, a CSV export and a daily report.
- **Redeem Code:** gift codes add subscription time, discount codes are saved for the next purchase. Admins create them in **Codes**.
- **Invite Friends:** when an invited friend gets paid time, the inviter gets free days (3 by default). Set it in **Referrals**.
- **Support Ticket:** users write inside the bot, admins reply or close from the message or from **Tickets**.

> [!CAUTION]
> The **Usage** plugin gives admins `.Run` and `.Sh`, which execute Python and shell commands on your server. Keep `ADMINS` limited to people you fully trust.

---

## Build a plugin

Create `TNTSelf/plugins/Hello.py`:

```python
from TNTSelf import client

__NAME__ = "Hello"
client.HELP.update({__NAME__: {
    "Help": "To Say Hello!",
    "Commands": {"{CMD}Hello <Name>": {"Help": "To Greet Someone"}},
}})

@client.Command(command=r"Hello\s+(.+)")
async def hello(event):
    await event.edit(f"**֍ Hello** `{event.pattern_match.group(1)}`")
```

Then register it:

- [ ] Add `"Hello"` to `TNTSelf/migrated.py` so it loads
- [ ] Add it to `CATEGORY_SEEDS` in `TNTSelf/plugins/MainHelp.py` so `.Help` lists it
- [ ] Match the wording of similar plugins, as described in [RULES.md](RULES.md)

```text
TNTSelf/
├── bot/           manager bot (install, panel, admin)
├── events/        command decorators
├── functions/     shared helpers (AI, database, economy, markets)
├── plugins/       userbot features
│   ├── ai/        AI providers
│   └── games/     group games
└── migrated.py    list of plugins to load
```

---

## Troubleshooting

<details>
<summary><b>A command does nothing</b></summary>

> Check that it starts with a dot and that you sent it yourself. `.Ping` tells you whether the userbot is running, `.Status` whether your self is active, and load failures are reported to the log group.

</details>

<details>
<summary><b>The panel or a button menu does not open</b></summary>

> Enable inline mode for your manager bot: BotFather, `/setinline`.

</details>

<details>
<summary><b>Where is my data?</b></summary>

> In PostgreSQL when `DATABASE_URL` is set, otherwise in the SQLite file at `SQLITE_PATH`. Downloads go to `MAINPATH`. Keep both between deployments.

</details>

<details>
<summary><b>How do I update?</b></summary>

A restart alone does not install new packages, so rebuild the image:

```bash
git pull
docker build -t tntself .
docker rm -f tntself
docker run -d --name tntself --env-file .env -v tntself-data:/data tntself
```

</details>

---

## Safety

> [!WARNING]
> A session string gives **full access** to a Telegram account. Never share it, your login code or your 2FA password.

> [!NOTE]
> AI features such as Secretary, Summary and Suggest send message text to external AI services. Voice to text sends audio to an external speech service.

Userbots are subject to Telegram's terms. Automating an account too aggressively can get it limited, so use it responsibly.

<div align="center">

[Version](VERSION) &nbsp;|&nbsp; [Changelog](CHANGELOG.md) &nbsp;|&nbsp; [Rules](RULES.md)

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:22d3ee,50:2563eb,100:0f172a&height=120&section=footer" width="100%" alt="">

</div>
