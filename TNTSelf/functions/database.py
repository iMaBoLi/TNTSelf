from redis import Redis
from TNTSelf import config
import sqlite3
import json
import os

class REDISDB:
    def __init__(self, userid):
        self.userid = userid
        self.db = Redis(
                host=config.REDIS_URL,
                password=config.REDIS_PASS,
                port=int(config.REDIS_PORT),
                decode_responses=True,
            )
        self.set = self.db.set
        self.get = self.db.get
        self.keys = self.db.keys
        self.ping = self.db.ping
        self.delete = self.db.delete
        self.recache()

    def recache(self):
        self.cache = {}
        if self.userid not in self.keys():
            self.set(str(self.userid), str({}))
        for key in self.keys():
            value = self.get(str(key))
            try:
                key = eval(key)
            except:
                pass
            try:
                value = eval(value)
            except:
                pass
            self.cache[key] = value

    def set_key(self, key, value):
        value = str(value)
        try:
            value = eval(value)
        except:
            pass
        self.cache[self.userid][key] = value
        return self.set(str(self.userid), str(self.cache[self.userid]))

    def get_key(self, key):
        if self.userid not in self.keys():
            self.set(str(self.userid), str({}))
            self.cache[self.userid] = {}
        if key in self.cache[self.userid]:
            return self.cache[self.userid][key]

    def del_key(self, key):
        if key in self.cache[self.userid]:
            del self.cache[self.userid][key]
            return self.set(str(self.userid), str(self.cache[self.userid]))
        
    def flushall(self):
        self.db.flushall()
        self.cache = {}
        return True

class SQLITEDB:
    def __init__(self, userid):
        self.userid = userid
        self.dbname = "../TNTSELF.db"
        self.conn = sqlite3.connect(self.dbname)
        self.cursor = self.conn.cursor()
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

    def load_cache(self):
        self.cursor.execute("""
            SELECT key, value FROM TNTDB WHERE userid = ?
        """, (self.userid,))
        rows = self.cursor.fetchall()
        self.cache = {key: value for key, value in rows}

    def set_key(self, key, value):
        if isinstance(value, (dict, list)):
            value = json.dumps(value)
        elif value is None:
            value = ""
        self.cache[key] = value
        self.cursor.execute("""
            INSERT OR REPLACE INTO TNTDB (userid, key, value) VALUES (?, ?, ?)
        """, (self.userid, key, value))
        self.conn.commit()

    def get_key(self, key):
        if key in self.cache:
            value = self.cache[key]
            try:
                value = json.loads(value)
            except (json.JSONDecodeError, TypeError):
                pass
            return value
        self.cursor.execute("""
            SELECT value FROM TNTDB WHERE userid = ? AND key = ?
        """, (self.userid, key))
        result = self.cursor.fetchone()
        if result:
            value = result[0]
            try:
                value = json.loads(value)
            except (json.JSONDecodeError, TypeError):
                pass
            self.cache[key] = value
            return value
        return None

    def del_key(self, key):
        if key in self.cache:
            del self.cache[key]
        self.cursor.execute("""
            DELETE FROM TNTDB WHERE userid = ? AND key = ?
        """, (self.userid, key))
        self.conn.commit()
        
    def export_db(self):
        self.cursor.execute("SELECT userid, key, value FROM TNTDB")
        rows = self.cursor.fetchall()
        result = {}
        for userid, key, value in rows:
            if userid not in result:
                result[userid] = {}
            try:
                result[userid][key] = json.loads(value)
            except (json.JSONDecodeError, TypeError):
                result[userid][key] = value
        return json.dumps(result, ensure_ascii=False, indent=4)

    def flushall(self):
        self.cache = {}
        self.cursor.execute("""
            DELETE FROM TNTDB WHERE userid = ?
        """, (self.userid,))
        self.conn.commit()

DATABASE = SQLITEDB