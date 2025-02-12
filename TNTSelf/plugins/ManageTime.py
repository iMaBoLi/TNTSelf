from TNTSelf import client
from telethon import functions
from .Variebels import add_items
from async_cron.job import CronJob
import random

async def namechanger():
    for sinclient in client.clients:
        sinclient = client.clients[sinclient]
        NAME_LIST = sinclient.DB.get_key("NAME_LIST")
        nmode = sinclient.DB.get_key("NAME_MODE") or "OFF"
        if nmode == "ON" and NAME_LIST:
            tfont = sinclient.DB.get_key("TIME_FONT") or 1
            chname = await add_items(text=random.choice(NAME_LIST), time=True, font=tfont)
            sname = chname.split("/")
            fname = sname[0]
            lname = sname[1] if len(sname) > 1 else ""
            try:
                await sinclient(functions.account.UpdateProfileRequest(first_name=fname, last_name=lname))
            except:
                pass

async def biochanger():
    for sinclient in client.clients:
        sinclient = client.clients[sinclient]
        BIO_LIST = sinclient.DB.get_key("BIO_LIST")
        bmode = sinclient.DB.get_key("BIO_MODE") or "OFF"
        if bmode == "ON" and BIO_LIST:
            tfont = sinclient.DB.get_key("TIME_FONT") or 1
            chbio = await add_items(text=random.choice(BIO_LIST), time=True, font=tfont)
            try:
                await sinclient(functions.account.UpdateProfileRequest(about=str(chbio)))
            except:
                pass
            
namechange = CronJob(name="NameChanger").every(1).minute.go(namechanger)
biochange = CronJob(name="BioChanger").every(1).minute.go(biochanger)
client.CronJob.add_job(namechange)
client.CronJob.add_job(biochange)