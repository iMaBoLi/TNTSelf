from PIL import Image, ImageDraw, ImageOps
import random

class PhotoCollage:
    def __init__(self, image_list, output_path):
        self.image_list = image_list
        self.output_path = output_path
        self.canvas_width = 1600
        self.image_spacing = 20
        self.image_border = 5
        self.padding = 40
        self.min_row_height = 320
        self.max_row_height = 400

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
                [x - radius, y - radius, x + radius, y + radius],
                fill=(*self.get_random_color(), random.randint(30, 80)),
                outline=None
            )

        return background

    def calculate_random_rows(self, num_images):
        rows = []
        remaining = num_images
        while remaining >= 2:
            max_row = min(5, remaining)
            if remaining <= 5:
                rows.append(remaining)
                break
            count = random.randint(2, max_row)
            rows.append(count)
            remaining -= count
        return rows

    def create_collage(self):
        images = [Image.open(img).convert('RGB') for img in self.image_list]
        num_images = len(images)
        rows_layout = self.calculate_random_rows(num_images)

        all_row_heights = []
        row_image_groups = []
        image_index = 0

        for row_count in rows_layout:
            row_images = images[image_index:image_index + row_count]
            image_index += row_count
            aspect_ratios = [img.width / img.height for img in row_images]
            total_aspect = sum(aspect_ratios)
            row_height = random.randint(self.min_row_height, self.max_row_height)
            scale = (self.canvas_width - (row_count - 1) * self.image_spacing - 2 * self.padding) / total_aspect
            row_heights = int(scale)
            all_row_heights.append(row_heights)
            row_image_groups.append((row_images, aspect_ratios, row_heights))

        total_height = sum(all_row_heights) + (len(all_row_heights) - 1) * self.image_spacing + 2 * self.padding
        background = self.create_gradient_background(self.canvas_width, total_height)

        y_offset = self.padding
        for row_images, aspect_ratios, row_height in row_image_groups:
            x_offset = self.padding
            for img, aspect in zip(row_images, aspect_ratios):
                new_w = int(row_height * aspect)
                new_h = int(row_height)
                resized = img.resize((new_w, new_h), Image.LANCZOS)
                bordered = ImageOps.expand(resized, border=self.image_border, fill='white')
                background.paste(bordered, (x_offset, y_offset))
                x_offset += new_w + self.image_spacing
            y_offset += row_height + self.image_spacing

        background.save(self.output_path, format='PNG', quality=100)