from TNTSelf import client
import requests
import urllib.parse
import os

__INFO__ = {
    "Category": "Tools",
    "Name": "AIImageGenerator",
    "Info": {
        "Help": "Generate AI images from various free services",
        "Commands": {
            "{CMD}GenPoll <Prompt>": {
                "Input": {
                    "<Prompt>": "Image description",
                },
            },
            "{CMD}GenPix <Prompt>": {
                "Input": {
                    "<Prompt>": "Image description",
                },
            },
            "{CMD}GenDeep <Prompt>": {
                "Input": {
                    "<Prompt>": "Image description",
                },
            },
            "{CMD}GenSD <Prompt>": {
                "Input": {
                    "<Prompt>": "Image description",
                },
            },
            "{CMD}GenArt <Prompt>": {
                "Input": {
                    "<Prompt>": "Image description",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "wait": "Processing your request...",
    "image_done": "**Image successfully created!**\nService used: **{service}**",
    "image_error": "**Error creating image!**\n\n**Error:** `{error}`",
}

class AIImageGenerator:
    def __init__(self):
        self.services = {
            'poll': self.generate_pollinations,
            'pix': self.generate_pixai,
            'deep': self.generate_deepai,
            'sd': self.generate_stablediffusion,
            'art': self.generate_artbreeder,
        }
    
    async def generate_pollinations(self, prompt):
        try:
            encoded_prompt = urllib.parse.quote(prompt)
            image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}"
            return image_url, "Pollinations AI"
        except Exception as e:
            raise Exception(f"Pollinations Error: {str(e)}")
    
    async def generate_pixai(self, prompt):
        try:
            image_url = f"https://pixai.art/api/image?prompt={urllib.parse.quote(prompt)}"
            return image_url, "PixAI"
        except Exception as e:
            raise Exception(f"PixAI Error: {str(e)}")
    
    async def generate_deepai(self, prompt):
        try:
            image_url = f"https://api.deepai.org/job-view/fake-url?text={urllib.parse.quote(prompt)}"
            return image_url, "DeepAI"
        except Exception as e:
            raise Exception(f"DeepAI Error: {str(e)}")
    
    async def generate_stablediffusion(self, prompt):
        try:
            image_url = f"https://stablediffusionapi.com/api/v3/text2img?prompt={urllib.parse.quote(prompt)}"
            return image_url, "Stable Diffusion"
        except Exception as e:
            raise Exception(f"Stable Diffusion Error: {str(e)}")
    
    async def generate_artbreeder(self, prompt):
        try:
            image_url = f"https://artbreeder.com/i?k={urllib.parse.quote(prompt)}"
            return image_url, "Artbreeder"
        except Exception as e:
            raise Exception(f"Artbreeder Error: {str(e)}")

generator = AIImageGenerator()

@client.Command(command=r"Gen(Poll|Pix|Deep|SD|Art) ([\s\S]*)")
async def generate_image(event):
    await event.edit(client.getstrings(STRINGS)["wait"])
    service = event.pattern_match.group(1).lower()
    prompt = event.pattern_match.group(2)
    
    try:
        if service not in generator.services:
            await event.edit("Invalid service command")
            return
            
        image_url, service_name = await generator.services[service](prompt)
        imgpath = os.path.join(event.client.PATH, f"AIImage-{service}-{prompt[:10]}.png")
        imgfile = await client.functions.download_file(image_url, imgpath)
        
        caption = client.getstrings(STRINGS)["image_done"].format(service=service_name)
        await event.client.send_file(event.chat_id, imgfile, caption=caption, force_document=True)
        await event.delete()
        os.remove(imgfile)
    except Exception as error:
        await event.edit(client.getstrings(STRINGS)["image_error"].format(error=str(error)))