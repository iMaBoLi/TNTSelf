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

GEMINI_SESSION = None

STRINGS = {
    "set_api": "**The Gemini API Key** ( `{}` ) **has been saved successfully!**",
    "no_api": "**The Gemini API Key is not set!**",
    "invalid_api": "**The Gemini API Key is invalid!**",
    "clear_session": "**The current Gemini session has been cleared!**",
    "no_session": "**No Gemini session available to export!**",
    "export_success": "**Session exported successfully!**",
    "gemini_error": "**An error occurred while communicating with Gemini:** `{}`",
    "gemini_response": "**Gemini Response:**\n\n`{}`",
    "session_created": "**A new Gemini session has been created!**",
}

@client.Command(command="SetGeminiKey (.*)")
async def set_gemini_key(event):
    await event.edit(client.STRINGS["wait"])
    api_key = event.pattern_match.group(1)
    client.DB.set_key("GEMINI_APIKEY", api_key)
    await event.edit(client.getstrings(STRINGS)["set_api"].format(api_key))

@client.Command(command="Gemini (.*)")
async def gemini_chat(event):
    await event.edit(client.STRINGS["wait"])
    global GEMINI_SESSION
    user_message = event.pattern_match.group(1)
    apikey = client.DB.get_key("GEMINI_APIKEY")
    if not apikey:
        return await event.edit(client.getstrings(STRINGS)["no_api"])
    try:
        if GEMINI_SESSION is None:
            geminiclient = genai.Client(api_key=apikey)
            GEMINI_SESSION = geminiclient.chats.create(model='gemini-2.0-flash-001')
            await event.edit(client.getstrings(STRINGS)["session_created"])
        response = GEMINI_SESSION.send_message(user_message)
        gemini_response = response.text
        await event.edit(client.getstrings(STRINGS)["gemini_response"].format(gemini_response))
    except Exception as error:
        if "API key not valid" in str(error):
            return await event.edit(client.getstrings(STRINGS)["invalid_api"])
        else:
            return await event.edit(client.getstrings(STRINGS)["gemini_error"].format(error))

@client.Command(command="ClearGemini")
async def cleargemini(event):
    await event.edit(client.STRINGS["wait"])
    global GEMINI_SESSION
    GEMINI_SESSION = None
    await event.edit(client.getstrings(STRINGS)["clear_session"])

@client.Command(command="ExportGemini")
async def exportgemini(event):
    await event.edit(client.STRINGS["wait"])
    if GEMINI_SESSION is None or not GEMINI_SESSION._curated_history:
        return await event.edit(client.getstrings(STRINGS)["no_session"])
    html_content = """
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Gemini Chat Session</title>
        <style>
            body {
                background: #1e1e2f;
                color: #f5f5f5;
                font-family: Arial, sans-serif;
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
                text-align: right;
            }
            .gemini {
                background-color: #3c3c5a;
                float: left;
                text-align: left;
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
        <h1>Gemini Chat Session</h1>
        <br>
        <br>
    """
    for msg in GEMINI_SESSION._curated_history:
        role = "user" if msg.role == "user" else "gemini"
        text = msg.parts[0].text.replace('\n', '<br>')
        html_content += f'<div class="message {role} clearfix">{text}</div>'
    html_content += """
        </div>
    </body>
    </html>
    """
    file_name = os.path.join(event.client.PATH, "Gemini.html")
    with open(file_name, "w", encoding="utf-8") as f:
        f.write(html_content)
    await event.client.send_file(event.chat_id, file_name, caption=client.getstrings(STRINGS)["export_success"])
    os.remove(file_name)
    await event.delete()
    
@client.Command(command="GeminiImage (.*)")
async def geminiimage(event):
    await event.edit(client.STRINGS["wait"])
    prompt = event.pattern_match.group(1)
    apikey = client.DB.get_key("GEMINI_APIKEY")
    if not apikey:
        return await event.edit(client.getstrings(STRINGS)["no_api"])
    try:
        geminiclient = genai.Client(api_key=apikey)
        response = geminiclient.models.generate_images(
            model='imagen-3.0-generate-002',
            prompt=prompt,
                config=genai.types.GenerateImagesConfig(
                number_of_images=1,
                include_rai_reason=True,
                output_mime_type='image/jpeg',
            ),
        )
        
        if not response or not response.parts or not hasattr(response.parts[0], 'inline_data'):
            return await event.edit("تصویری برای این درخواست تولید نشد.")
        img_data = response.parts[0].inline_data.data
        file_name = "generated_image.jpg"
        with open(file_name, "wb") as f:
            f.write(img_data)
        await event.client.send_file(event.chat_id, file_name, caption=f"تصویر تولید شده برای:\n`{prompt}`")
        os.remove(file_name)
    except Exception as error:
        return await event.edit(f"خطا در تولید تصویر: `{error}`")
        
import openai
import requests
from TNTSelf import client
from datetime import datetime
import os

STRINGS.update({
    "no_openai_api": "The OpenAI API Key is not set!",
    "set_openai_api": "The OpenAI API Key ( {} ) has been saved successfully!",
    "image_gen_success": "Image generated successfully!",
    "image_gen_error": "An error occurred while generating the image: {}",
})

@client.Command(command="SetOpenaiKey (.*)")
async def set_openai_key(event):
    api_key = event.pattern_match.group(1)
    client.DB.set_key("OPENAI_APIKEY", api_key)
    await event.edit(client.getstrings(STRINGS)["set_openai_api"].format(api_key))

@client.Command(command="OpenaiImage (.*)")
async def generate_openai_image(event):
    prompt = event.pattern_match.group(1)
    apikey = client.DB.get_key("OPENAI_APIKEY")

    if not apikey:
        return await event.edit(client.getstrings(STRINGS)["no_openai_api"])

    try:
        openai.api_key = apikey

        response = openai.Image.create(
            prompt=prompt,
            n=1,
            size="1024x1024"
        )

        image_url = response['data'][0]['url']
        image_data = requests.get(image_url).content
        file_name = f"openai_image_{datetime.now().strftime('%Y%m%d%H%M%S')}.png"

        with open(file_name, "wb") as f:
            f.write(image_data)

        await event.client.send_file(event.chat_id, file_name, caption=client.getstrings(STRINGS)["image_gen_success"])
        os.remove(file_name)

    except Exception as e:
        await event.edit(client.getstrings(STRINGS)["image_gen_error"].format(e))