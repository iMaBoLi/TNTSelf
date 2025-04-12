from TNTSelf import client
from google import genai
from datetime import datetime
import os

__INFO__ = {
    "Category": "Tools",
    "Name": "GeminiChat",
    "Info": {
        "Help": "Use Google Gemini for chat and manage sessions.",
        "Commands": {
            "{CMD}StartSession": "Start a new chat session.",
            "{CMD}ClearSession": "Clear the current chat session.",
            "{CMD}ExportSession": "Export the current chat session to an HTML file.",
            "{CMD}GeminiChat <Text>": "Send a message to Gemini and get a response."
        },
    },
}
client.functions.AddInfo(__INFO__)

# Global variable for storing chat sessions
CHAT_SESSION = []

STRINGS = {
    "start_session": "**A new chat session has been started!**",
    "clear_session": "**The current chat session has been cleared!**",
    "no_session": "**No chat session available to export!**",
    "export_success": "**Chat session exported successfully!**\n\n`{}`",
    "add_message": "**Message added to the chat!**",
    "no_api_key": "**The Gemini API key is not set! Please use `{CMD}SetGeminiKey` to set it.**",
    "invalid_api_key": "**The Gemini API key is invalid!**",
    "gemini_error": "**An error occurred while communicating with Gemini:** `{}`",
    "gemini_response": "**Gemini Response:** `{}`",
}

@client.Command(command="SetGeminiKey (.*)")
async def set_gemini_key(event):
    await event.edit(client.STRINGS["wait"])
    api_key = event.pattern_match.group(1)
    client.DB.set_key("GEMINI_APIKEY", api_key)
    await event.edit(f"**Gemini API Key has been set successfully!**")

@client.Command(command="StartSession")
async def start_session(event):
    global CHAT_SESSION
    CHAT_SESSION = []  # Clear current session
    await event.edit(client.getstrings(STRINGS)["start_session"])

@client.Command(command="ClearSession")
async def clear_session(event):
    global CHAT_SESSION
    CHAT_SESSION = []  # Clear messages
    await event.edit(client.getstrings(STRINGS)["clear_session"])

@client.Command(command="GeminiChat (.*)")
async def gemini_chat(event):
    global CHAT_SESSION
    await event.edit(client.STRINGS["wait"])
    user_message = event.pattern_match.group(1)
    apikey = client.DB.get_key("GEMINI_APIKEY")

    if not apikey:
        return await event.edit(client.getstrings(STRINGS)["no_api_key"])

    # Add user message to session
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    CHAT_SESSION.append({"sender": "User", "text": user_message, "timestamp": timestamp})

    try:
        geminiclient = genai.Client(api_key=apikey)
        response = await geminiclient.aio.models.generate_content(
            model="gemini-2.0-flash", 
            contents=user_message,
        )
        gemini_response = response.text
    except Exception as error:
        if "API key not valid" in str(error):
            return await event.edit(client.getstrings(STRINGS)["invalid_api_key"])
        else:
            return await event.edit(client.getstrings(STRINGS)["gemini_error"].format(error))

    # Add Gemini response to session
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    CHAT_SESSION.append({"sender": "Gemini", "text": gemini_response, "timestamp": timestamp})

    await event.edit(client.getstrings(STRINGS)["gemini_response"].format(gemini_response))

@client.Command(command="ExportSession")
async def export_session(event):
    await event.edit(client.STRINGS["wait"])
    global CHAT_SESSION
    if not CHAT_SESSION:
        return await event.edit(client.getstrings(STRINGS)["no_session"])

    html_content = "<html><body><h1>Gemini Chat Session</h1><ul>"
    for msg in CHAT_SESSION:
        html_content += f"<li><b>[{msg['timestamp']}] {msg['sender']}:</b> {msg['text']}</li>"
    html_content += "</ul></body></html>"

    # Save to file
    file_name = "gemini_chat_session.html"
    with open(file_name, "w", encoding="utf-8") as f:
        f.write(html_content)

    # Send the file
    await event.client.send_file(event.chat_id, file_name, caption=client.getstrings(STRINGS)["export_success"].format(file_name))
    os.remove(file_name)  # Clean up the file