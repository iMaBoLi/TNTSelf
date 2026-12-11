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
