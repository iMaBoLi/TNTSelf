from TNTSelf import client

@client.Command(command="Telegram", onlySudo=False)
async def codes(event):
    mes = " ".join(event.text)
    await client.bot.send_message(m, mes)
