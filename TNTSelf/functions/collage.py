from PIL import Image, ImageDraw, ImageOps
import random
import math

class PhotoCollage:
    def __init__(self, image_list, output_path):
        self.image_list = image_list
        self.output_path = output_path
        self.canvas_width = 1200
        self.max_height = 1800
        self.image_spacing = 15
        self.image_border = 3
        self.padding = 25
        self.frame_width = 20
        self.min_row_height = 250

    def get_random_color(self):
        return random.choice([
            (232, 67, 147), (102, 204, 255), (255, 153, 51),
            (76, 175, 80), (156, 39, 176), (255, 235, 59),
            (33, 150, 243), (233, 30, 99), (255, 152, 0)
        ])

    def create_background(self, width, height):
        return Image.new('RGB', (width, height), self.get_random_color())

    def add_frame(self, image):
        bordered = ImageOps.expand(image, border=self.image_border, fill='white')
        framed = ImageOps.expand(
            bordered, 
            border=(self.frame_width, self.frame_width, self.frame_width, self.frame_width),
            fill=self.get_random_color()
        )
        draw = ImageDraw.Draw(framed)
        draw.rectangle(
            [(self.frame_width, self.frame_width), 
             (framed.width-self.frame_width, framed.height-self.frame_width)],
            outline=(200, 200, 200), 
            width=3
        )
        return framed

    def calculate_rows(self, num_images):
        if num_images <= 2:
            return [num_images]
        elif num_images <= 6:
            row1 = math.ceil(num_images * 0.6)
            return [row1, num_images - row1]
        else:
            rows = []
            remaining = num_images
            while remaining > 0:
                count = min(4 if len(rows) < 2 else 5, remaining)
                rows.append(count)
                remaining -= count
            return rows

    def create_collage(self):
        images = [Image.open(img).convert('RGB') for img in self.image_list]
        num_images = len(images)
        rows_layout = self.calculate_rows(num_images)
        
        content_width = self.canvas_width - 2 * self.frame_width
        content_height = self.max_height - 2 * self.frame_width
        
        background = self.create_background(content_width, content_height)
        y_offset = self.padding
        image_index = 0
        
        for row_count in rows_layout:
            row_images = images[image_index:image_index+row_count]
            image_index += row_count
            
            total_aspect = sum(img.width/img.height for img in row_images)
            available_width = content_width - (self.image_spacing * (row_count - 1)) - 2*self.padding
            scale = max(available_width / total_aspect, self.min_row_height / min(img.height for img in row_images))
            row_height = int(scale)
            
            x_offset = self.padding
            
            for img in row_images:
                aspect = img.width / img.height
                new_w = int(scale * aspect)
                new_h = row_height
                
                resized = img.resize((new_w, new_h), Image.LANCZOS)
                bordered = ImageOps.expand(resized, border=self.image_border, fill='white')
                background.paste(bordered, (x_offset, y_offset))
                x_offset += new_w + self.image_spacing
            
            y_offset += row_height + self.image_spacing
        
        final_content = background.crop((0, 0, content_width, min(y_offset, content_height)))
        framed = self.add_frame(final_content)
        framed.save(self.output_path, format='PNG', quality=95)