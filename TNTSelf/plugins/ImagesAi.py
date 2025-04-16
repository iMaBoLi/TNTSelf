from TNTSelf import client
import requests
import urllib.parse
import os
import io
import base64
from PIL import Image
from diffusers import StableDiffusionPipeline, EulerDiscreteScheduler
import stability_sdk
import replicate
from stability_sdk import client as stability_client

__INFO__ = {
    "Category": "Tools",
    "Name": "AIImageGeneratorPro",
    "Info": {
        "Help": "Generate AI images using multiple methods and APIs",
        "Commands": {
            "{CMD}GenSD <Prompt>": {
                "Input": {
                    "<Prompt>": "Image description",
                },
            },
            "{CMD}GenPoll <Prompt>": {
                "Input": {
                    "<Prompt>": "Image description",
                },
            },
            "{CMD}GenKarlo <Prompt>": {
                "Input": {
                    "<Prompt>": "Image description",
                },
            },
            "{CMD}GenProdia <Prompt>": {
                "Input": {
                    "<Prompt>": "Image description",
                },
            },
            "{CMD}GenStability <Prompt>": {
                "Input": {
                    "<Prompt>": "Image description",
                },
            },
            "{CMD}GenReplicate <Prompt>": {
                "Input": {
                    "<Prompt>": "Image description",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "wait": "🔄 Generating your image...",
    "image_done": "✅ **Image generated successfully!**\nMethod: **{method}**",
    "image_error": "❌ **Failed to generate image!**\nError: `{error}`",
    "model_load": "⚙️ Loading AI model...",
    "api_key_missing": "🔑 API key missing for {service}",
}

class AIGeneratorPro:
    def __init__(self):
        self.sd_model = None
        self.stability_api = None
        self.replicate_api = None
        
        # Initialize APIs if keys are available
        if os.getenv("STABILITY_KEY"):
            self.stability_api = stability_client.StabilityInference(
                key=os.getenv("STABILITY_KEY"),
                verbose=True
            )
        
        if os.getenv("REPLICATE_KEY"):
            self.replicate_api = replicate.Client(api_token=os.getenv("REPLICATE_KEY"))
    
    async def load_sd_model(self):
        """Load local Stable Diffusion model"""
        if self.sd_model is None:
            await client.print_log(STRINGS["model_load"])
            model_id = "stabilityai/stable-diffusion-2-1"
            scheduler = EulerDiscreteScheduler.from_pretrained(model_id, subfolder="scheduler")
            self.sd_model = StableDiffusionPipeline.from_pretrained(
                model_id,
                scheduler=scheduler,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
            ).to(self.device)
    
    async def generate_sd(self, prompt):
        """Generate using local Stable Diffusion"""
        try:
            await self.load_sd_model()
            image = self.sd_model(prompt).images[0]
            img_bytes = io.BytesIO()
            image.save(img_bytes, format='PNG')
            img_bytes.seek(0)
            return img_bytes, "Stable Diffusion (Local)"
        except Exception as e:
            raise Exception(f"SD Error: {str(e)}")
    
    async def generate_stability(self, prompt):
        """Generate using Stability AI API"""
        try:
            if not self.stability_api:
                raise Exception(STRINGS["api_key_missing"].format(service="Stability AI"))
            
            responses = self.stability_api.generate(
                prompt=prompt,
                width=512,
                height=512,
                samples=1
            )
            
            for resp in responses:
                for artifact in resp.artifacts:
                    if artifact.finish_reason == stability_sdk.generation.FILTER:
                        raise Exception("Content filter triggered")
                    if artifact.type == stability_sdk.generation.ARTIFACT_IMAGE:
                        img_bytes = io.BytesIO(artifact.binary)
                        return img_bytes, "Stability AI"
            
            raise Exception("No image generated")
        except Exception as e:
            raise Exception(f"Stability Error: {str(e)}")
    
    async def generate_replicate(self, prompt):
        """Generate using Replicate API"""
        try:
            if not self.replicate_api:
                raise Exception(STRINGS["api_key_missing"].format(service="Replicate"))
            
            output = self.replicate_api.run(
                "stability-ai/stable-diffusion:ac732df83cea7fff18b8472768c88ad041fa750ff7682a21affe81863cbe77e4",
                input={"prompt": prompt}
            )
            
            if not output:
                raise Exception("Empty response from Replicate")
            
            img_url = output[0]
            response = requests.get(img_url)
            response.raise_for_status()
            
            return io.BytesIO(response.content), "Replicate SD"
        except Exception as e:
            raise Exception(f"Replicate Error: {str(e)}")
    
    async def generate_pollinations(self, prompt):
        """Generate using Pollinations API"""
        try:
            url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt)}"
            response = requests.get(url, stream=True)
            response.raise_for_status()
            return io.BytesIO(response.content), "Pollinations AI"
        except Exception as e:
            raise Exception(f"Pollinations Error: {str(e)}")
    
    async def generate_karlo(self, prompt):
        """Generate using Kakao Karlo API"""
        try:
            headers = {"Content-Type": "application/json"}
            data = {"prompt": prompt, "width": 512, "height": 512}
            
            response = requests.post(
                "https://api.kakaobrain.com/v1/inference/karlo/t2i",
                headers=headers,
                json=data
            )
            response.raise_for_status()
            
            image_data = response.json()["images"][0]["image"]
            return io.BytesIO(base64.b64decode(image_data)), "Kakao Karlo"
        except Exception as e:
            raise Exception(f"Karlo Error: {str(e)}")
    
    async def generate_prodia(self, prompt):
        """Generate using Prodia API"""
        try:
            response = requests.post(
                "https://api.prodia.com/generate",
                json={"prompt": prompt, "model": "sdv1_4.ckpt"}
            )
            response.raise_for_status()
            
            job_id = response.json()["job"]
            while True:
                status = requests.get(f"https://api.prodia.com/job/{job_id}").json()
                if status["status"] == "succeeded":
                    img_response = requests.get(status["imageUrl"])
                    img_response.raise_for_status()
                    return io.BytesIO(img_response.content), "Prodia SD"
                elif status["status"] == "failed":
                    raise Exception("Prodia generation failed")
        except Exception as e:
            raise Exception(f"Prodia Error: {str(e)}")

generator = AIGeneratorPro()

@client.Command(command=r"Gen(SD|Stability|Replicate|Poll|Karlo|Prodia) ([\s\S]*)")
async def generate_image(event):
    await event.edit(STRINGS["wait"])
    method = event.pattern_match.group(1).lower()
    prompt = event.pattern_match.group(2)
    
    try:
        if method == "sd":
            img_data, method_name = await generator.generate_sd(prompt)
        elif method == "stability":
            img_data, method_name = await generator.generate_stability(prompt)
        elif method == "replicate":
            img_data, method_name = await generator.generate_replicate(prompt)
        elif method == "poll":
            img_data, method_name = await generator.generate_pollinations(prompt)
        elif method == "karlo":
            img_data, method_name = await generator.generate_karlo(prompt)
        elif method == "prodia":
            img_data, method_name = await generator.generate_prodia(prompt)
        else:
            await event.edit("Invalid generation method")
            return
        
        temp_file = os.path.join(client.PATH, f"ai_{method}_{prompt[:10]}.png")
        with open(temp_file, "wb") as f:
            if isinstance(img_data, io.BytesIO):
                f.write(img_data.getvalue())
            else:
                f.write(img_data)
        
        await event.client.send_file(
            event.chat_id,
            temp_file,
            caption=STRINGS["image_done"].format(method=method_name),
            force_document=True
        )
        await event.delete()
        os.remove(temp_file)
        
    except Exception as e:
        await event.edit(STRINGS["image_error"].format(error=str(e)))