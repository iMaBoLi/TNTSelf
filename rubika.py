import asyncio
from rubpy import Client
from rubpy.sessions import StringSession

async def main():
    client = Client(name=StringSession())
    await client.connect()

    session_string = await client.session.save(file_name="rubikases.txt")
    
    print(f"\n✅ Session String:\n{session_string}")
    
    await client.disconnect()

asyncio.run(main())