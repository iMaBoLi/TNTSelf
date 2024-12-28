from redis import Redis
from TNTSelf import config
import json
import os

def get_data(self, key):
    data = self.get(str(self.userid))
    try:
        data = eval(data)
    except:
        pass
    if key in data:
        return data[key]

class DATABASE:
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
        for key in self.keys():
            self.cache.update({key: self.get_key(key)})
        if self.userid not in self.cache:
            self.cache.update({self.userid: {}})
            return self.set(str(self.userid), str({}))

    def set_key(self, key, value):
        value = str(value)
        try:
            value = eval(value)
        except:
            pass
        cache = self.cache[self.userid]
        cache.update({key: value})
        return self.set(str(self.userid), str(cache))

    def get_key(self, key):
        if self.userid not in self.cache:
            self.cache.update({self.userid: {}})
            self.set(str(self.userid), str({}))
        if key in self.cache[self.userid]:
            return self.cache[self.userid][key]
        get = get_data(self, key)
        self.cache[self.userid].update({key: get})
        return get

    def del_key(self, key):
        cache = self.cache[self.userid]
        if key in cache:
            del cache[key]
            return self.set(str(self.userid), str(cache))
        
    def flushall(self):
        for x in self.keys():
            self.del_key(x)
        return True

class LOCALDB:
    def __init__(self, userid):
        self.userid = userid
        self.dbname = "../tmp/TNTDB.json"
        self.cache = {}
        self.re_data()

    def get_data(self):
        if os.path.isfile(self.dbname):
            with open(self.dbname, "r") as dbdata:
                data = eval(dbdata.read())
        else:
            data = {}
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