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

import requests
import os

REPLICATE_API_URL = "https://api.replicate.com/v1/predictions"
REPLICATE_MODEL = "stability-ai/sdxl"
REPLICATE_VERSION = "fbe8d18c... (برو از replicate.com کپی کن)"

STRINGS.update({
    "set_api": "**Replicate API Key** ( `{}` ) **has been saved successfully!**",
    "no_api": "**The Replicate API Key is not set!**",
    "gen_error": "**An error occurred while generating the image:** `{}`",
    "gen_wait": "**Generating image... please wait!**",
    "image_sent": "**Here is your generated image!**",
})

@client.Command(command="SetReplicateKey (.*)")
async def set_replicate_key(event):
    api_key = event.pattern_match.group(1)
    client.DB.set_key("REPLICATE_APIKEY", api_key)
    await event.edit(client.getstrings(STRINGS)["set_api"].format(api_key))

@client.Command(command="GenImage (.*)")
async def generate_image(event):
    prompt = event.pattern_match.group(1)
    apikey = client.DB.get_key("REPLICATE_APIKEY")
    
    if not apikey:
        return await event.edit(client.getstrings(STRINGS)["no_api"])

    await event.edit(client.getstrings(STRINGS)["gen_wait"])

    headers = {
        "Authorization": f"Token {apikey}",
        "Content-Type": "application/json"
    }

    payload = {
        "version": REPLICATE_VERSION,
        "input": {
            "prompt": prompt
        }
    }

    try:
        response = requests.post(REPLICATE_API_URL, json=payload, headers=headers)
        result = response.json()
        prediction_url = result["urls"]["get"]

        # منتظر بمون تا پردازش کامل شه
        while True:
            prediction = requests.get(prediction_url, headers=headers).json()
            if prediction["status"] == "succeeded":
                image_url = prediction["output"][0]
                break
            elif prediction["status"] == "failed":
                raise Exception("Image generation failed.")
        
        await client.send_file(event.chat_id, image_url, caption=client.getstrings(STRINGS)["image_sent"])

    except Exception as e:
        await event.edit(client.getstrings(STRINGS)["gen_error"].format(str(e)))


from TNTSelf import client
import requests
import urllib.parse

STRINGS.update({
    "generating": "**در حال ساخت تصویر...**",
    "image_done": "**اینم تصویر ساخته‌شده بر اساس متن تو:**",
    "image_error": "**خطایی در ساخت تصویر پیش اومد:** `{}`"
})

@client.Command(command="GenImage2 (.*)")
async def generate_image_free(event):
    prompt = event.pattern_match.group(1)
    await event.edit(client.getstrings(STRINGS)["generating"])

    try:
        encoded_prompt = urllib.parse.quote(prompt)
        image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}"
        await event.client.send_file(event.chat_id, image_url, caption=client.getstrings(STRINGS)["image_done"])
    except Exception as e:
        await event.edit(client.getstrings(STRINGS)["image_error"].format(str(e)))