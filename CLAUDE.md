# CLAUDE.md

Rules for any AI agent working in this repo. Branch: `railway`. Push changes directly to it.

## Token efficiency (from drona23/claude-token-efficient)
- Read existing files before writing. Do not re-read unless changed.
- Thorough in reasoning, concise in output.
- Skip files over 100KB unless required.
- No sycophantic openers or closing fluff.
- No emojis or em-dashes.
- Do not guess APIs, versions, flags, commit SHAs, or package names. Verify by reading code or docs first.

## Command output (from rtk-ai/rtk)
- RTK compresses command output (tests, diffs, logs, builds) before the agent reads it. Install: `curl -fsSL https://raw.githubusercontent.com/rtk-ai/rtk/master/install.sh | sh`, then `rtk init -g`.
- Run commands normally or prefixed with `rtk` (e.g. `rtk git status`). Treat the condensed output as the complete result.
- Batch related commands into one call to avoid extra turns.
- Truncated output states its own recovery path.
- Re-run as `rtk bypass <cmd>` only when the result is unusable: empty when output was expected, contradicting its exit code, or garbled.
- `rtk gain` shows tokens saved.

## Workflow
- Commits end with a blank line, then: `Co-authored-by: Railway <68434857+railway-app[bot]@users.noreply.github.com>`
- Never commit secrets or tokens.
