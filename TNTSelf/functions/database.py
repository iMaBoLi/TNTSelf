import json
import os
import sqlite3
import time
from pathlib import Path

import psycopg2
from redis import Redis
from TNTSelf import config


class DATABASE:
    """Small synchronous key/value store with PostgreSQL on Railway.

    SQLite remains available for local development when DATABASE_URL is absent.
    """

    def __init__(self, userid):
        self.userid = str(userid)
        self.database_url = os.getenv("DATABASE_URL")
        self.is_postgres = bool(self.database_url)
        if self.is_postgres:
            dsn = self.database_url.replace("postgres://", "postgresql://", 1)
            attempts = int(os.getenv("DB_CONNECT_ATTEMPTS", "10"))
            last_error = None
            for attempt in range(attempts):
                try:
                    self.conn = psycopg2.connect(
                        dsn,
                        connect_timeout=int(os.getenv("DB_CONNECT_TIMEOUT", "5")),
                        sslmode=os.getenv("DB_SSLMODE", "require"),
                    )
                    last_error = None
                    break
                except psycopg2.OperationalError as exc:
                    last_error = exc
                    if attempt + 1 < attempts:
                        time.sleep(int(os.getenv("DB_RETRY_INTERVAL", "3")))
            if last_error:
                raise last_error
            self.cursor = self.conn.cursor()
            self.placeholder = "%s"
        else:
            db_path = Path(os.getenv("SQLITE_PATH", str(Path.cwd() / "TNTSELF.db")))
            db_path.parent.mkdir(parents=True, exist_ok=True)
            self.conn = sqlite3.connect(str(db_path), timeout=30)
            self.cursor = self.conn.cursor()
            self.placeholder = "?"
        self.cache = {}
        self.create_table()
        self.load_cache()

    def create_table(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS TNTDB (
                userid TEXT NOT NULL,
                key TEXT NOT NULL,
                value TEXT NOT NULL,
                PRIMARY KEY (userid, key)
            )
        """)
        self.conn.commit()

    def _execute(self, query, params=()):
        self.cursor.execute(query.replace("?", self.placeholder), params)

    def load_cache(self):
        self._execute("SELECT key, value FROM TNTDB WHERE userid = ?", (self.userid,))
        self.cache = {key: value for key, value in self.cursor.fetchall()}

    @staticmethod
    def _serialize(value):
        if isinstance(value, (dict, list, bool, int, float)):
            return json.dumps(value, ensure_ascii=False)
        return "" if value is None else str(value)

    @staticmethod
    def _deserialize(value):
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value

    def set_key(self, key, value):
        key = str(key)
        value = self._serialize(value)
        self.cache[key] = value
        if self.is_postgres:
            self._execute("""
                INSERT INTO TNTDB (userid, key, value) VALUES (?, ?, ?)
                ON CONFLICT (userid, key) DO UPDATE SET value = EXCLUDED.value
            """, (self.userid, key, value))
        else:
            self._execute("""
                INSERT OR REPLACE INTO TNTDB (userid, key, value) VALUES (?, ?, ?)
            """, (self.userid, key, value))
        self.conn.commit()
        return True

    def get_key(self, key):
        key = str(key)
        if key in self.cache:
            return self._deserialize(self.cache[key])
        self._execute("SELECT value FROM TNTDB WHERE userid = ? AND key = ?", (self.userid, key))
        row = self.cursor.fetchone()
        if row:
            self.cache[key] = row[0]
            return self._deserialize(row[0])
        return None

    def del_key(self, key):
        key = str(key)
        self.cache.pop(key, None)
        self._execute("DELETE FROM TNTDB WHERE userid = ? AND key = ?", (self.userid, key))
        self.conn.commit()
        return True

    def export_db(self):
        self.cursor.execute("SELECT userid, key, value FROM TNTDB")
        result = {}
        for userid, key, value in self.cursor.fetchall():
            result.setdefault(userid, {})[key] = self._deserialize(value)
        return result

    def flushall(self):
        self.cache.clear()
        self._execute("DELETE FROM TNTDB WHERE userid = ?", (self.userid,))
        self.conn.commit()
        return True

    def close(self):
        self.cursor.close()
        self.conn.close()


class REDISDB:
    """Legacy Redis adapter. DATABASE is the default persistent store."""

    def __init__(self, userid):
        if not config.REDIS_URL:
            raise RuntimeError("REDIS_URL is not configured; use DATABASE_URL/PostgreSQL")
        self.userid = str(userid)
        self.db = Redis.from_url(config.REDIS_URL, decode_responses=True)
        self.cache = {}
        self.recache()

    def recache(self):
        raw = self.db.get(self.userid)
        self.cache[self.userid] = json.loads(raw) if raw else {}
        return self.cache

    def set_key(self, key, value):
        self.cache.setdefault(self.userid, {})[str(key)] = value
        return self.db.set(self.userid, json.dumps(self.cache[self.userid], ensure_ascii=False))

    def get_key(self, key):
        return self.cache.setdefault(self.userid, {}).get(str(key))

    def del_key(self, key):
        self.cache.setdefault(self.userid, {}).pop(str(key), None)
        return self.db.set(self.userid, json.dumps(self.cache[self.userid], ensure_ascii=False))

    def flushall(self):
        self.db.delete(self.userid)
        self.cache[self.userid] = {}
        return True
