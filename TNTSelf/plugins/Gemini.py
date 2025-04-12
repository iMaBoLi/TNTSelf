from TNTSelf import client
from google import genai
from datetime import datetime
import os

__INFO__ = {
    "Category": "Tools",
    "Name": "Gemini",
    "Info": {
        "Help": "Use Google Gemini for chat and manage sessions.",
        "Commands": {
            "{CMD}SetGeminiKey <Key>": "Set Google Gemini API Key.",
            "{CMD}Gemini <Text>": "Send a message to Gemini and get a response (stored in session).",
            "{CMD}ClearGeminiSession": "Clear the current Gemini chat session.",
            "{CMD}ExportGeminiSession": "Export the current Gemini chat session to an HTML file."
        },
    },
}
client.functions.AddInfo(__INFO__)

# Store the active session globally
GEMINI_SESSION = None

STRINGS = {
    "set_api": "**The Gemini API Key** ( `{}` ) **has been saved successfully!**",
    "no_api": "**The Gemini API Key is not set!**",
    "invalid_api": "**The Gemini API Key is invalid!**",
    "clear_session": "**The current Gemini session has been cleared!**",
    "no_session": "**No Gemini session available to export!**",
    "export_success": "**Session exported successfully!**\n\n`{}`",
    "gemini_error": "**An error occurred while communicating with Gemini:** `{}`",
    "gemini_response": "**Gemini Response:** `{}`",
    "session_created": "**A new Gemini session has been created!**",
}

@client.Command(command="SetGeminiKey (.*)")
async def set_gemini_key(event):
    api_key = event.pattern_match.group(1)
    client.DB.set_key("GEMINI_APIKEY", api_key)
    await event.edit(client.getstrings(STRINGS)["set_api"].format(api_key))

@client.Command(command="Gemini (.*)")
async def gemini_chat(event):
    global GEMINI_SESSION
    user_message = event.pattern_match.group(1)
    apikey = client.DB.get_key("GEMINI_APIKEY")

    if not apikey:
        return await event.edit(client.getstrings(STRINGS)["no_api"])

    if GEMINI_SESSION is None:
        # Create a new session if it doesn't exist
        GEMINI_SESSION = genai.Client(api_key=apikey).aio.models.start_session(
            model="gemini-2.0-flash"
        )
        await event.edit(client.getstrings(STRINGS)["session_created"])

    # Send the message to Gemini
    try:
        response = await GEMINI_SESSION.generate_content(contents=user_message)
        gemini_response = response.text
    except Exception as error:
        if "API key not valid" in str(error):
            return await event.edit(client.getstrings(STRINGS)["invalid_api"])
        else:
            return await event.edit(client.getstrings(STRINGS)["gemini_error"].format(error))

    await event.edit(client.getstrings(STRINGS)["gemini_response"].format(gemini_response))

@client.Command(command="ClearGeminiSession")
async def clear_gemini_session(event):
    global GEMINI_SESSION
    if GEMINI_SESSION:
        GEMINI_SESSION.close()
        GEMINI_SESSION = None
    await event.edit(client.getstrings(STRINGS)["clear_session"])

@client.Command(command="ExportGeminiSession")
async def export_gemini_session(event):
    if GEMINI_SESSION is None or not GEMINI_SESSION.history:
        return await event.edit(client.getstrings(STRINGS)["no_session"])

    # Generate HTML content from session history
    html_content = "<html><body><h1>Gemini Chat Session</h1><ul>"
    for msg in GEMINI_SESSION.history:
        sender = "User" if msg.sender == "user" else "Gemini"
        html_content += f"<li><b>[{msg.timestamp}] {sender}:</b> {msg.text}</li>"
    html_content += "</ul></body></html>"

    # Save to file
    file_name = "gemini_chat_session.html"
    with open(file_name, "w", encoding="utf-8") as f:
        f.write(html_content)

    # Send the file
    await client.send_file(event.chat_id, file_name, caption=client.getstrings(STRINGS)["export_success"].format(file_name))
    os.remove(file_name)  # Clean up the file