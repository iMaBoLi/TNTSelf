# Test report — 1.18.0

Environment: Ubuntu, Python 3.14 venv, project requirements installed (except the two `git+` dependencies
`image_slicer`, `pytgcalls`, which failed to resolve/are not installed here), SQLite backend.

## Executed and passed (`pytest tests` → 15 passed)
| Test | Result |
|---|---|
| Syntax of every `.py` file (AST parse) | pass |
| en/fa locale key parity, placeholder parity, empty values | pass |
| Fallback language, unknown-key detection, dynamic variables | pass |
| 101 legacy bot translations preserved | pass |
| Language persistence (self + per-user bot) in DB | pass |
| DB CRUD, persistence across reconnect, idempotent migrations | pass |
| Migration of a pre-existing legacy `TNTDB` keeps data | pass |
| Backup → modify → restore roundtrip (no deletion) | pass |
| Backup path traversal blocked; corrupt backup rejected | pass |
| SQL-injection-style key stored safely (parameterised queries) | pass |
| Plugin registry (duplicates, load status, runtime errors) | pass |
| Baseline comparison: no file/command/callback/function/table lost | pass (2 documented exceptions) |
| Import of every plugin (`tools/smoke_load.py`) with dummy credentials | 188/189 load; 0 duplicate commands |

## Failed / not run
- `ImageSlicer.py` fails to import here only because the git dependency `image_slicer` is not installed in the test venv (installed by the Dockerfile). Not verified live.
- **Not executed** (needs real Telegram account/API credentials, PostgreSQL, or external services): real login, every plugin command's runtime behaviour, inline buttons/callbacks, `.Health` / `.DBBackup` / `.DBRestore` / `.DLMega` over Telegram, PostgreSQL code path (SQL is shared with SQLite; `ON CONFLICT … excluded` is valid in both), Docker build, Railway deployment, resource usage under load.

## Known remaining limitations
See README "Scope of this release".
