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

class LOCALDB:
    def __init__(self, userid):
        self.userid = userid
        self.path = "../tmp/"
        self.dbname = self.path + "TNTDB.json"
        self.cache = {}
        self.re_data()
    def get_data(self):
        if os.path.exists(self.dbname):
            with open(self.dbname, "r") as dbdata:
                data = eval(dbdata.read())
        else:
            data = {}
            if not os.path.exists(self.path):
                os.mkdir(self.path)
            with open(self.dbname, "w") as dbfile:
                dbfile.write(str(data))
        return data

    def re_data(self):
        data = self.get_data()
        if self.userid not in data:
            data.update({self.userid: {}})
            self.save(data)
        self.cache = data

    def set_key(self, key, value):
        data = self.cache
        data[self.userid].update({key: value})
        return self.save(data)
        
    def del_key(self, key):
        data = self.cache
        if key in data[self.userid]:
            del data[self.userid][key]
            return self.save(data)
            
    def get_key(self, key):
        if key in self.cache[self.userid]:
            return self.cache[self.userid].get(key)
        
    def save(self, data):
        with open(self.dbname, "w") as dbfile:
            dbfile.write(str(data))
        self.re_data()
        return True

class SQLITEDB:
    def __init__(self, userid):
        self.userid = userid
        self.path = "../tmp/"
        self.dbname = self.path + "TNTDB.sqlite"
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
            except json.JSONDecodeError:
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
            except json.JSONDecodeError:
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

    def flushall(self):
        self.cache = {}
        self.cursor.execute("""
            DELETE FROM TNTDB WHERE userid = ?
        """, (self.userid,))
        self.conn.commit()

DATABASE = SQLITEDB