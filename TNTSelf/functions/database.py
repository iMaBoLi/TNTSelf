import json
import os
import sqlite3
import time
from pathlib import Path
from threading import RLock

import psycopg2


class DATABASE:
    """Persistent per-user key/value storage."""

    def __init__(self, userid):
        self.userid = str(userid)
        self.database_url = os.getenv("DATABASE_URL")
        self.is_postgres = bool(self.database_url)
        self._lock = RLock()
        self._closed = False
        if not self.is_postgres and (os.getenv("RAILWAY_PROJECT_ID") or os.getenv("RAILWAY_ENVIRONMENT")):
            raise RuntimeError("DATABASE_URL is required on Railway; attach a PostgreSQL service")
        if self.is_postgres:
            dsn = self.database_url.replace("postgres://", "postgresql://", 1)
            attempts = max(1, int(os.getenv("DB_CONNECT_ATTEMPTS", "10")))
            last_error = None
            for attempt in range(attempts):
                try:
                    self.conn = psycopg2.connect(
                        dsn,
                        connect_timeout=max(1, int(os.getenv("DB_CONNECT_TIMEOUT", "5"))),
                        sslmode=os.getenv("DB_SSLMODE", "require"),
                        application_name="TNTSelf",
                    )
                    last_error = None
                    break
                except psycopg2.OperationalError as exc:
                    last_error = exc
                    if attempt + 1 < attempts:
                        time.sleep(max(1, int(os.getenv("DB_RETRY_INTERVAL", "3"))))
            if last_error:
                raise last_error
            self.placeholder = "%s"
        else:
            db_path = Path(os.getenv("SQLITE_PATH", str(Path.cwd() / "TNTSELF.db")))
            db_path.parent.mkdir(parents=True, exist_ok=True)
            self.conn = sqlite3.connect(str(db_path), timeout=30, check_same_thread=False)
            self.conn.execute("PRAGMA journal_mode=WAL")
            self.conn.execute("PRAGMA busy_timeout=30000")
            self.placeholder = "?"
        self.cache = {}
        self.create_table()
        self.migrate()
        self.load_cache()

    def _execute(self, query, params=()):
        # Never reuse a cursor across Telegram event handlers. A shared cursor can
        # be closed by another lifecycle operation while commands are executing.
        cursor = self.conn.cursor()
        cursor.execute(query.replace("?", self.placeholder), params)
        return cursor

    def create_table(self):
        with self._lock:
            cursor = self._execute("""
                CREATE TABLE IF NOT EXISTS TNTDB (
                    userid TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    PRIMARY KEY (userid, key)
                )
            """)
            cursor.close()
            self.conn.commit()

    # ---- migrations -------------------------------------------------------
    # Each migration is (version, description, [sql statements]). They are
    # additive only: existing TNTDB rows are never modified or dropped.
    MIGRATIONS = (
        (1, "baseline TNTDB key/value schema", []),
        (2, "index on key for cross-user lookups",
         ["CREATE INDEX IF NOT EXISTS idx_tntdb_key ON TNTDB (key)"]),
    )

    def migrate(self):
        with self._lock:
            self._execute("""
                CREATE TABLE IF NOT EXISTS TNT_MIGRATIONS (
                    version INTEGER PRIMARY KEY,
                    description TEXT NOT NULL,
                    applied_at BIGINT NOT NULL
                )
            """).close()
            self.conn.commit()
            cursor = self._execute("SELECT version FROM TNT_MIGRATIONS")
            done = {row[0] for row in cursor.fetchall()}
            cursor.close()
            for version, description, statements in self.MIGRATIONS:
                if version in done:
                    continue
                try:
                    for statement in statements:
                        self._execute(statement).close()
                    self._execute(
                        "INSERT INTO TNT_MIGRATIONS (version, description, applied_at) VALUES (?, ?, ?)",
                        (version, description, int(time.time())),
                    ).close()
                    self.conn.commit()
                except Exception:
                    self.conn.rollback()
                    raise

    def schema_version(self):
        with self._lock:
            cursor = self._execute("SELECT MAX(version) FROM TNT_MIGRATIONS")
            row = cursor.fetchone()
            cursor.close()
            return row[0] or 0

    # ---- backup / restore -------------------------------------------------
    @staticmethod
    def backup_dir():
        path = Path(os.getenv("BACKUP_DIR", str(Path.cwd() / "backups")))
        path.mkdir(parents=True, exist_ok=True)
        return path.resolve()

    def _safe_backup_path(self, name):
        """Resolve ``name`` inside backup_dir(); reject path traversal."""
        base = self.backup_dir()
        target = (base / Path(str(name)).name).resolve()
        if target.parent != base:
            raise ValueError("Backup path escapes the backup directory")
        return target

    def backup(self, name=None, all_users=True):
        """Write an atomic JSON snapshot; returns the file path."""
        with self._lock:
            if all_users:
                cursor = self._execute("SELECT userid, key, value FROM TNTDB ORDER BY userid, key")
            else:
                cursor = self._execute(
                    "SELECT userid, key, value FROM TNTDB WHERE userid = ? ORDER BY key", (self.userid,))
            rows = [list(row) for row in cursor.fetchall()]
            cursor.close()
        payload = {"format": 1, "schema_version": self.schema_version(),
                   "created_at": int(time.time()), "rows": rows}
        name = name or time.strftime("tntself-backup-%Y%m%d-%H%M%S.json")
        target = self._safe_backup_path(name)
        tmp = target.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, target)
        return target

    def restore(self, name, overwrite=True):
        """Restore a snapshot in ONE transaction. Existing keys are kept
        unless ``overwrite`` is true; nothing is ever deleted. Returns rows applied."""
        target = self._safe_backup_path(name)
        payload = json.loads(target.read_text(encoding="utf-8"))
        rows = payload.get("rows")
        if payload.get("format") != 1 or not isinstance(rows, list):
            raise ValueError("Unsupported backup file")
        for row in rows:
            if not (isinstance(row, list) and len(row) == 3 and all(isinstance(x, str) for x in row)):
                raise ValueError("Corrupted backup file")
        conflict = "DO UPDATE SET value = excluded.value" if overwrite else "DO NOTHING"
        with self._lock:
            try:
                for userid, key, value in rows:
                    self._execute(
                        f"INSERT INTO TNTDB (userid, key, value) VALUES (?, ?, ?) "
                        f"ON CONFLICT (userid, key) {conflict}", (userid, key, value)).close()
                self.conn.commit()
            except Exception:
                self.conn.rollback()
                raise
            self.load_cache()
        return len(rows)

    def list_backups(self):
        return sorted(p.name for p in self.backup_dir().glob("*.json"))

    def load_cache(self):
        with self._lock:
            cursor = self._execute("SELECT key, value FROM TNTDB WHERE userid = ?", (self.userid,))
            rows = cursor.fetchall()
            cursor.close()
            self.cache = {key: value for key, value in rows}

    @staticmethod
    def _serialize(value):
        if isinstance(value, (dict, list, bool, int, float)):
            return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        return "" if value is None else str(value)

    @staticmethod
    def _deserialize(value):
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value

    def set_key(self, key, value):
        key, value = str(key), self._serialize(value)
        with self._lock:
            if self.is_postgres:
                cursor = self._execute("""
                    INSERT INTO TNTDB (userid, key, value) VALUES (?, ?, ?)
                    ON CONFLICT (userid, key) DO UPDATE SET value = EXCLUDED.value
                """, (self.userid, key, value))
            else:
                cursor = self._execute("""
                    INSERT INTO TNTDB (userid, key, value) VALUES (?, ?, ?)
                    ON CONFLICT(userid, key) DO UPDATE SET value = excluded.value
                """, (self.userid, key, value))
            cursor.close()
            self.conn.commit()
            self.cache[key] = value
        return True

    def get_key(self, key):
        key = str(key)
        with self._lock:
            if key in self.cache:
                return self._deserialize(self.cache[key])
            cursor = self._execute("SELECT value FROM TNTDB WHERE userid = ? AND key = ?", (self.userid, key))
            row = cursor.fetchone()
            cursor.close()
            if row is None:
                return None
            self.cache[key] = row[0]
            return self._deserialize(row[0])

    def del_key(self, key):
        key = str(key)
        with self._lock:
            cursor = self._execute("DELETE FROM TNTDB WHERE userid = ? AND key = ?", (self.userid, key))
            cursor.close()
            self.conn.commit()
            self.cache.pop(key, None)
        return True

    def export_db(self):
        with self._lock:
            cursor = self._execute("SELECT userid, key, value FROM TNTDB")
            rows = cursor.fetchall()
            cursor.close()
            result = {}
            for userid, key, value in rows:
                result.setdefault(userid, {})[key] = self._deserialize(value)
            return result

    def flushall(self):
        with self._lock:
            cursor = self._execute("DELETE FROM TNTDB WHERE userid = ?", (self.userid,))
            cursor.close()
            self.conn.commit()
            self.cache.clear()
        return True

    def close(self):
        with self._lock:
            if self._closed:
                return
            self._closed = True
            self.conn.close()
