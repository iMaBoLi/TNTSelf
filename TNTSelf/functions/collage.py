from PIL import Image, ImageDraw, ImageOps
import random
import math

class PhotoCollage:
    def __init__(self, image_list, output_path):
        self.image_list = image_list
        self.output_path = output_path
        self.canvas_width = 1200
        self.max_height = 1800
        self.image_spacing = 8
        self.image_border = 3
        self.padding = 20

    def get_random_color(self):
        return random.choice([
            (232, 67, 147), (102, 204, 255), (255, 153, 51),
            (76, 175, 80), (156, 39, 176), (255, 235, 59),
            (33, 150, 243), (233, 30, 99), (255, 152, 0),
            (0, 150, 136), (63, 81, 181), (121, 85, 72),
            (255, 87, 34), (96, 125, 139), (0, 188, 212),
            (205, 220, 57), (158, 158, 158), (171, 71, 188)
        ])

    def create_random_background(self, width, height):
        bg_type = random.choice(['gradient', 'solid', 'pattern'])
        
        if bg_type == 'gradient':
            color1 = self.get_random_color()
            color2 = self.get_random_color()
            background = Image.new('RGB', (width, height), color1)
            draw = ImageDraw.Draw(background)
            
            for y in range(height):
                ratio = y / height
                r = int(color1[0] * (1 - ratio) + color2[0] * ratio)
                g = int(color1[1] * (1 - ratio) + color2[1] * ratio)
                b = int(color1[2] * (1 - ratio) + color2[2] * ratio)
                draw.line([(0, y), (width, y)], fill=(r, g, b))
        
        elif bg_type == 'pattern':
            background = Image.new('RGB', (width, height), (240, 240, 240))
            draw = ImageDraw.Draw(background)
            for x in range(0, width, 40):
                for y in range(0, height, 40):
                    if (x + y) % 80 == 0:
                        draw.rectangle([x, y, x+40, y+40], fill=self.get_random_color())
        
        else:
            background = Image.new('RGB', (width, height), self.get_random_color())
        
        return background

    def add_fancy_frame(self, image):
        frame_width = random.randint(25, 40)
        frame_color = self.get_random_color()
        inner_color = (random.randint(230, 255), random.randint(230, 255), random.randint(230, 255))
        
        framed = ImageOps.expand(
            ImageOps.expand(image, border=self.image_border, fill=inner_color),
            border=frame_width, 
            fill=frame_color
        )
        
        draw = ImageDraw.Draw(framed)
        
        for i in range(3):
            offset = frame_width - (i * 5)
            if offset > 0:
                draw.rectangle(
                    [(offset, offset), (framed.width-offset, framed.height-offset)],
                    outline=(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)), 
                    width=2
                )
        
        return framed

    def calculate_row_layout(self, row_images, available_width):
        total_aspect = sum(img.width/img.height for img in row_images)
        spacing = self.image_spacing * (len(row_images) - 1)
        return (available_width - spacing) / total_aspect

    def create_collage(self):
        images = [Image.open(img).convert('RGB') for img in self.image_list]
        
        frame_width = 40
        content_width = self.canvas_width - 2 * frame_width
        content_height = self.max_height - 2 * frame_width
        
        background = self.create_random_background(content_width, content_height)
        y_offset = self.padding
        i = 0
        
        while i < len(images) and y_offset < content_height:
            row_size = min(random.randint(3, 6), len(images)-i)
            row_images = images[i:i+row_size]
            i += row_size
            
            available_width = content_width - 2*self.padding
            try:
                scale = self.calculate_row_layout(row_images, available_width)
                row_height = int(scale)
            except:
                continue
                
            x_offset = self.padding
            
            for img in row_images:
                aspect = img.width / img.height
                new_w = int(scale * aspect)
                new_h = row_height
                
                resized = img.resize((new_w, new_h), Image.LANCZOS)
                border_color = self.get_random_color()
                bordered = ImageOps.expand(resized, border=self.image_border, fill=border_color)
                
                if x_offset + new_w <= content_width - self.padding:
                    background.paste(bordered, (x_offset, y_offset))
                    x_offset += new_w + self.image_spacing
            
            y_offset += row_height + self.image_spacing
        
        final_content = background.crop((0, 0, content_width, min(y_offset, content_height)))
        framed = self.add_fancy_frame(final_content)
        framed.save(self.output_path, format='PNG', quality=95)