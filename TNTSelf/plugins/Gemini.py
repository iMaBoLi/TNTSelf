from TNTSelf import client
from google import genai
from datetime import datetime
import os

__NAME__ = "Gemini"
__INFO__ = {
    "Help": "To Use Gemini For Answers And Manage Sessions!",
    "Commands": {
        "{CMD}SetGeminiKey <Key>": {
            "Help": "Set Gemini API Key",
            "Input": {
                "<Key>": "Gemini Api Key",
            },
        },
        "{CMD}Gemini <Text>": {
            "Help": "Send Answer To Gemini And Get Response",
            "Input": {
                "<Text>": "Your Answer",
            },
        },
        "{CMD}ClearGemini": {
            "Help": "To Clear The Gemini Chat Session",
        },
        "{CMD}ExportGemini": {
            "Help": "To Export Gemini Chat Session To An HTML file",
        },
    }
}
client.HELP.update({__NAME__: __INFO__})

GEMINI_SESSION = None

STRINGS = {
    "setapi": "**{STR} The Gemini API Key** ( `{}` ) **Has Been Saved!**",
    "noapi": "**{STR} The Gemini API Key Is Not Saved!**",
    "invapi": "**{STR} The Gemini API Key Is Invalid!**",
    "clearsession": "**{STR} The Gemini Session Has Been Cleared!**",
    "nosession": "**{STR} The Gemini Session Is Not Available!**",
    "exported": "**{STR} The Gemini Session Exported!**",
    "errorgem": "**{STR} The Error While Getting Gemini Response!**\n\n**{STR} Error:** ( `{}` )",
    "askgem": "**{STR} Your Message:** ( `{}` )\n\n**{STR} Gemini Response:**",
    "responsegem": "**{STR} Gemini:**\n\n{}",
}

@client.Command(command="SetGeminiKey (.*)")
async def set_gemini_key(event):
    await event.edit(client.STRINGS["wait"])
    api_key = event.pattern_match.group(1)
    event.client.DB.set_key("GEMINI_APIKEY", api_key)
    await event.edit(client.getstrings(STRINGS)["setapi"].format(api_key))

@client.Command(command=r"Gemini ([\s\S]*)")
async def gemini_chat(event):
    await event.edit(client.STRINGS["wait"])
    global GEMINI_SESSION
    user_message = event.pattern_match.group(1)
    apikey = event.client.DB.get_key("GEMINI_APIKEY")
    if not apikey:
        return await event.edit(client.getstrings(STRINGS)["noapi"])
    try:
        if GEMINI_SESSION is None:
            geminiclient = genai.Client(api_key=apikey)
            HISTORY = []
            if GEMINI_SESSION and GEMINI_SESSION._curated_history:
                for msg in GEMINI_SESSION._curated_history:
                    HISTORY.append({"role": msg.role, "parts": [msg.parts[0].text]})
            GEMINI_SESSION = geminiclient.chats.create(
                model="gemini-2.0-flash-001",
                history=HISTORY,
            )
        response = GEMINI_SESSION.send_message(user_message)
        responsegem = response.text
        await event.edit(client.getstrings(STRINGS)["askgem"].format(user_message))
        await event.reply(client.getstrings(STRINGS)["responsegem"].format(responsegem))
    except Exception as error:
        if "API key not valid" in str(error):
            return await event.edit(client.getstrings(STRINGS)["invapi"])
        else:
            return await event.edit(client.getstrings(STRINGS)["errorgem"].format(error))

@client.Command(command="ClearGemini")
async def cleargemini(event):
    await event.edit(client.STRINGS["wait"])
    global GEMINI_SESSION
    GEMINI_SESSION = None
    await event.edit(client.getstrings(STRINGS)["clearsession"])

@client.Command(command="ExportGemini")
async def exportgemini(event):
    await event.edit(client.STRINGS["wait"])
    if GEMINI_SESSION is None or not GEMINI_SESSION._curated_history:
        return await event.edit(client.getstrings(STRINGS)["nosession"])
    html_content = """
    <html>
    <head>
        <meta charset="UTF-8">
        <title>• [ Gemini Ai Chat ] •</title>
        <style>
            body {
                background: #1e1e2f;
                color: #f5f5f5;
                font-family: Georgia, serif;
                padding: 30px;
            }
            .chat-box {
                max-width: 700px;
                margin: 0 auto;
                padding: 20px;
                background: #2e2e3f;
                border-radius: 15px;
                box-shadow: 0 0 10px rgba(0,0,0,0.5);
            }
            .message {
                padding: 10px 15px;
                margin: 10px 0;
                border-radius: 10px;
                max-width: 80%;
                word-wrap: break-word;
                clear: both;
            }
            .user {
                background-color: #4e8ef7;
                float: right;
                text-align: center;
            }
            .gemini {
                background-color: #3c3c5a;
                float: left;
                text-align: center;
            }
            h1 {
                text-align: center;
                color: #ffffff;
            }
            .clearfix::after {
                content: "";
                display: block;
                clear: both;
            }
        </style>
    </head>
    <body>
        <h1>• [ Gemini Ai Chat ] •</h1>
        <br>
        <br>
    """
    for msg in GEMINI_SESSION._curated_history:
        role = "user" if msg.role == "user" else "gemini"
        text = msg.parts[0].text.replace('\n', '<br>')
        text = text.replace('**', '<b>')
        text = text.replace('`', '<code>')
        text = text.replace('```', '<code>')
        html_content += f'<div class="message {role} clearfix">{text}</div>'
    html_content += """
        </div>
    </body>
    </html>
    """
    file_name = os.path.join(event.client.PATH, "Gemini.html")
    with open(file_name, "w", encoding="utf-8") as f:
        f.write(html_content)
    await event.client.send_file(event.chat_id, file_name, caption=client.getstrings(STRINGS)["exported"])
    os.remove(file_name)
    await event.delete()