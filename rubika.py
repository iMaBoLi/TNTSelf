import asyncio
from rubpy import Client
from rubpy.sessions import StringSession

async def main():
    client = Client(name=StringSession())
    await client.start()

    session_string = await client.export_session_string()
    
    print(f"\n✅ Session String:\n{session_string}")
    
    with open("rubika.session.txt", "w") as f:
        f.write(session_string)
    
    print("💾 Session string saved to rubika.session.txt")

    await client.disconnect()

asyncio.run(main())