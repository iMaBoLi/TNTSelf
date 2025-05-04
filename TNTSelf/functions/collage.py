from PIL import Image, ImageDraw, ImageOps
import random
import math

class PhotoCollage:
    def __init__(self, image_list, output_path):
        self.image_list = image_list
        self.output_path = output_path
        self.canvas_width = 1400
        self.max_height = 2000
        self.image_spacing = 25
        self.image_border = 5
        self.padding = 40
        self.min_row_height = 350

    def get_random_color(self):
        colors = [
            (232, 67, 147), (102, 204, 255), (255, 153, 51),
            (76, 175, 80), (156, 39, 176), (255, 235, 59),
            (33, 150, 243), (233, 30, 99), (255, 152, 0),
            (0, 150, 136), (63, 81, 181), (121, 85, 72),
            (255, 87, 34), (96, 125, 139), (0, 188, 212),
            (205, 220, 57), (158, 158, 158), (171, 71, 188),
            (255, 110, 64), (92, 107, 192), (229, 115, 153),
            (100, 181, 246), (77, 182, 172), (255, 138, 101)
        ]
        return random.choice(colors)

    def create_gradient_background(self, width, height):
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
        
        for _ in range(15):
            x, y = random.randint(0, width), random.randint(0, height)
            radius = random.randint(100, 300)
            draw.ellipse(
                [x-radius, y-radius, x+radius, y+radius],
                fill=(*self.get_random_color(), random.randint(30, 80)),
                outline=None
            )
        
        return background

    def calculate_random_rows(self, num_images):
        if num_images <= 3:
            return [num_images]
        
        rows = []
        remaining = num_images
        
        while remaining > 0:
            if remaining <= 4:
                rows.append(remaining)
                break
                
            max_in_row = min(6, remaining)
            min_in_row = max(2, math.floor(max_in_row/2))
            row_count = random.randint(min_in_row, max_in_row)
            rows.append(row_count)
            remaining -= row_count
        
        if len(rows) > 1 and rows[-1] == 1:
            rows[-2] -= 1
            rows[-1] += 1
        
        return rows

    def create_collage(self):
        images = [Image.open(img).convert('RGB') for img in self.image_list]
        num_images = len(images)
        rows_layout = self.calculate_random_rows(num_images)
        
        required_height = sum(
            [self.min_row_height + self.image_spacing] * len(rows_layout)
        ) + 2 * self.padding - self.image_spacing
        
        canvas_height = min(required_height, self.max_height)
        background = self.create_gradient_background(self.canvas_width, canvas_height)
        y_offset = self.padding
        image_index = 0
        
        for row_count in rows_layout:
            row_images = images[image_index:image_index+row_count]
            image_index += row_count
            
            total_aspect = sum(img.width/img.height for img in row_images)
            available_width = self.canvas_width - (self.image_spacing * (row_count - 1)) - 2*self.padding
            scale = available_width / total_aspect
            row_height = max(int(scale), self.min_row_height)
            
            x_offset = self.padding
            
            for img in row_images:
                aspect = img.width / img.height
                new_w = int(scale * aspect)
                new_h = row_height
                
                resized = img.resize((new_w, new_h), Image.LANCZOS)
                bordered = ImageOps.expand(resized, border=self.image_border, fill='white')
                
                mask = Image.new('L', (new_w + 2*self.image_border, new_h + 2*self.image_border), 0)
                draw = ImageDraw.Draw(mask)
                draw.rounded_rectangle(
                    [0, 0, new_w + 2*self.image_border - 1, new_h + 2*self.image_border - 1],
                    radius=20,
                    fill=255
                )
                
                background.paste(bordered, (x_offset, y_offset), mask)
                x_offset += new_w + self.image_spacing
            
            y_offset += row_height + self.image_spacing
        
        background.save(self.output_path, format='PNG', quality=100)