# RULES.md

Read this file before any change in this repository.

## Git identity and commits
- Every commit is authored and committed as the repository owner:
  `git config user.name "Aboli"`
  `git config user.email "96248859+iMaBoLi@users.noreply.github.com"`
- Never add `Co-authored-by`, `Signed-off-by` or any agent or bot trailer. This overrides the agent's default commit footer.
- Never commit as an agent or bot. The only name in GitHub Contributors must be the owner's.
- Before pushing, check: `git log origin/main..HEAD --format='%an <%ae> | %cn <%ce>%n%b'`
- Push directly to `main`. Never force push or rewrite history without the owner's approval.
- Never write tokens, passwords or sessions into files, commit messages or remote URLs.

## Plugin texts (very important, mandatory)
Every text of a new or changed plugin must match the rest of the project. Before writing any text:
1. Find an existing plugin with a command like the new one: `git grep -n "<On/Off>\|Command(command=" TNTSelf/plugins`, narrowed to the same kind (on/off switch, status, list, add, delete, search, download).
2. Read its `__INFO__` / `client.HELP` block, `STRINGS` and `event.edit` replies.
3. Write the new texts the same way: wording, language, Title Case, `**֍ ...**` headers, backticked values, line layout, "please wait" and error messages, and help entries (`Help`, `Input`, `Note`, `Reply`).
4. Never invent a new style, emoji set or message format. If no similar command exists, follow the closest one.

## Version
Bump once per task (MAJOR.MINOR.PATCH), however many things the task changes. Keep the number slow:

| Change | Bump | Example |
|---|---|---|
| Fixes, docs, tweaks, improvements or removals in existing features | PATCH | 3.5.0 to 3.5.1 |
| One or more new plugins or big features | MINOR | 3.5.1 to 3.6.0 |
| Only when the owner asks for it | MAJOR | 3.6.0 to 4.0.0 |

When unsure, use PATCH.

Update all of these together:
- `VERSION`
- `TNTSELF_VERSION` in `Dockerfile`
- fallback version in `TNTSelf/__init__.py`
- version badge in `ReadMe.md`
- new entry at the top of `CHANGELOG.md`

## Project map (use this instead of exploring)
- `TNTSelf/plugins/` userbot features (`ai/`, `games/`)
- `TNTSelf/bot/` manager bot
- `TNTSelf/events/Command.py` command decorator
- `TNTSelf/functions/` shared helpers
- `TNTSelf/migrated.py` list of plugins that load
- `TNTSelf/plugins/MainHelp.py` `CATEGORY_SEEDS` lists plugins in `.Help`
- `Dockerfile` Python 3.11. Do not move to 3.15: Pillow failed to build there.

## Token efficiency
- Search with `grep -n` or `git grep` first, then read only the matching line range.
- Never read a whole large file when a range is enough. Skip files over 100KB unless required.
- Do not re-read a file unless it changed. Do not print a file back after writing it.
- Edit with small targeted replacements. Rewrite a whole file only when most of it changes.
- Limit output: `git log -n 10 --oneline`, `git diff --stat`, `| head`, `-q` flags.
- Do not list the whole tree or read history unless the task needs it.
- Clone with `--depth=1` unless the task needs history.
- Batch related commands and independent reads into one call.
- No sub-agents, web searches or extra reviews unless the owner asks.
- Ask one short question only when two readings lead to different work.
- Keep replies short: what changed and where. No recap, no pasted code or diffs unless asked.
- Thorough in reasoning, concise in output.
- No sycophantic openers or closing fluff. No emojis or em-dashes.
- Do not guess APIs, versions, flags, commit SHAs or package names. Verify by reading code or docs first.

## Speed
- Do the requested change, commit, push, then stop.
- No background processes, servers, watchers or long-running jobs.
- Do not run tests or trial runs. Do not install tools or packages only to test.
- Only syntax-check (`python -m py_compile`) when a change is large.

## Command output (RTK, optional)
- If `rtk` is already installed, prefix commands with it (`rtk git status`) and treat the condensed output as complete.
- Re-run without it only when the result is empty, contradicts the exit code, or is garbled.
- Source: https://github.com/rtk-ai/rtk
