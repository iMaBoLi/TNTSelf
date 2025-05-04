from PIL import Image, ImageDraw, ImageOps
import random

class PhotoCollage:
    def __init__(self, images, clgimage):
        self.images = images
        self.clgimage = clgimage
        self.canvas_width = 1000
        self.max_height = 1500
        self.image_spacing = 5
        self.image_border = 2
        self.padding = 15

    def get_random_color(self):
        return random.choice([
            (255, 200, 200), (200, 255, 200), (200, 200, 255),
            (255, 255, 200), (255, 200, 255), (200, 255, 255),
            (230, 180, 180), (180, 230, 180), (180, 180, 230)
        ])

    def create_random_gradient(self, width, height):
        color1 = self.get_random_color()
        color2 = self.get_random_color()
        
        background = Image.new("RGB", (width, height), color1)
        draw = ImageDraw.Draw(background)
        
        for y in range(height):
            ratio = y / height
            r = int(color1[0] * (1 - ratio) + color2[0] * ratio)
            g = int(color1[1] * (1 - ratio) + color2[1] * ratio)
            b = int(color1[2] * (1 - ratio) + color2[2] * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))
        
        return background

    def add_random_frame(self, image):
        frame_types = [
            {"width": 20, "color": (100, 100, 100), "inner": 3},
            {"width": 25, "color": (150, 100, 50), "inner": 4},
            {"width": 30, "color": (70, 70, 120), "inner": 5}
        ]
        frame = random.choice(frame_types)
        
        if frame["inner"] > 0:
            image = ImageOps.expand(image, border=frame["inner"], fill="white")
        
        framed = ImageOps.expand(image, border=frame["width"], fill=frame["color"])
        draw = ImageDraw.Draw(framed)
        border = frame["width"]
        draw.rectangle([(border, border), (framed.width-border, framed.height-border)], 
                      outline=(200, 200, 200), width=2)
        
        return framed

    def calculate_row_layout(self, row_images, available_width):
        total_aspect = sum(img.width/img.height for img in row_images)
        spacing = self.image_spacing * (len(row_images) - 1)
        return (available_width - spacing) / total_aspect

    def create_collage(self):
        images = [Image.open(img).convert("RGB") for img in self.images]
        background = self.create_random_gradient(self.canvas_width, self.max_height)
        y_offset = self.padding
        i = 0
        
        while i < len(images) and y_offset < self.max_height:
            row_size = min(random.randint(3, 5), len(images)-i)
            row_images = images[i:i+row_size]
            i += row_size
            
            available_width = self.canvas_width - 2*self.padding
            try:
                scale = self.calculate_row_layout(row_images, available_width)
            except:
                continue
                
            row_height = int(scale)
            x_offset = self.padding
            
            for img in row_images:
                aspect = img.width / img.height
                new_w = int(scale * aspect)
                new_h = row_height
                
                resized = img.resize((new_w, new_h), Image.LANCZOS)
                bordered = ImageOps.expand(resized, border=self.image_border, fill="white")
                
                if x_offset + new_w <= self.canvas_width - self.padding:
                    background.paste(bordered, (x_offset, y_offset))
                    x_offset += new_w + self.image_spacing
            
            y_offset += row_height + self.image_spacing
        
        final_height = min(y_offset, self.max_height)
        final = background.crop((0, 0, self.canvas_width, final_height))
        framed = self.add_random_frame(final)
        framed.save(self.clgimage, "PNG")
