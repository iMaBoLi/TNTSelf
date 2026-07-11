from TNTSelf import config
import sqlite3
import json
import os

class DATABASE:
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
        return result

    def flushall(self):
        self.cache = {}
        self.cursor.execute("""
            DELETE FROM TNTDB WHERE userid = ?
        """, (self.userid,))
        self.conn.commit()