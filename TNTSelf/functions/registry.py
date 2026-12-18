"""Plugin registry: per-plugin load status, timing, errors and duplicate commands.

Pure Python (no Telegram imports) so it is unit-testable and never able to crash
the bot: every method is defensive.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class PluginRecord:
    name: str
    path: str
    status: str = "pending"          # pending | loaded | failed
    error: str = ""
    load_ms: float = 0.0
    loaded_at: float = 0.0
    commands: list = field(default_factory=list)
    runtime_errors: int = 0
    last_runtime_error: str = ""


class PluginRegistry:
    def __init__(self):
        self.records: dict[str, PluginRecord] = {}
        self.duplicates: list[tuple[str, str, str]] = []  # (pattern, first, second)
        self._owners: dict[str, str] = {}
        self._digest: dict[tuple[str, str], int] = {}  # (plugin, summary line) -> count since last digest

    def record_load(self, name, path, ok, error="", started=None):
        started = started if started is not None else time.perf_counter()
        rec = self.records.setdefault(name, PluginRecord(name, str(path)))
        rec.status = "loaded" if ok else "failed"
        rec.error = "" if ok else str(error)[:500]
        rec.load_ms = round((time.perf_counter() - started) * 1000, 2)
        rec.loaded_at = time.time()
        return rec

    def register_command(self, plugin, pattern):
        """Track the owner of a command pattern and remember collisions."""
        if not pattern:
            return True
        owner = self._owners.get(pattern)
        if owner is None:
            self._owners[pattern] = plugin
            self.records.setdefault(plugin, PluginRecord(plugin, "")).commands.append(pattern)
            return True
        if owner != plugin:
            self.duplicates.append((pattern, owner, plugin))
        return False

    def record_runtime_error(self, plugin, error):
        rec = self.records.setdefault(plugin, PluginRecord(plugin, ""))
        rec.runtime_errors += 1
        rec.last_runtime_error = str(error)[-500:]
        lines = [ln.strip() for ln in str(error).strip().splitlines() if ln.strip()]
        key = (plugin, (lines[-1] if lines else "unknown error")[:200])
        if key in self._digest or len(self._digest) < 500:
            self._digest[key] = self._digest.get(key, 0) + 1

    def drain_digest(self):
        """Return [(plugin, error line, count)] sorted by count and reset the counters."""
        items = sorted(((p, e, n) for (p, e), n in self._digest.items()), key=lambda x: -x[2])
        self._digest = {}
        return items

    def summary(self):
        loaded = [r for r in self.records.values() if r.status == "loaded"]
        failed = [r for r in self.records.values() if r.status == "failed"]
        return {"total": len(self.records), "loaded": len(loaded), "failed": len(failed),
                "duplicates": len(self.duplicates),
                "runtime_errors": sum(r.runtime_errors for r in self.records.values())}


REGISTRY = PluginRegistry()
