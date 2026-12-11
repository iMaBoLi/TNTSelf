from PIL import Image, ImageDraw, ImageOps
import random
import math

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
            (232, 67, 147), (102, 204, 255), (255, 153, 51), (76, 175, 80),
            (156, 39, 176), (255, 235, 59), (33, 150, 243), (233, 30, 99),
            (255, 152, 0), (0, 150, 136), (63, 81, 181), (121, 85, 72),
            (255, 87, 34), (96, 125, 139), (0, 188, 212), (205, 220, 57),
            (158, 158, 158), (171, 71, 188), (255, 110, 64), (92, 107, 192),
            (229, 115, 153), (100, 181, 246), (77, 182, 172), (255, 138, 101),
            (255, 215, 0), (139, 69, 19), (34, 139, 34), (220, 20, 60),
            (128, 0, 128), (255, 20, 147), (0, 255, 127), (70, 130, 180),
            (255, 69, 0), (124, 252, 0), (75, 0, 130), (218, 112, 214),
            (255, 245, 238), (173, 216, 230), (240, 128, 128), (144, 238, 144)
        ]
        return random.choice(colors)

    def create_gradient_background(self, width, height):
        gradient_type = random.choice(["vertical", "horizontal", "radial"])
        color1 = self.get_random_color()
        color2 = self.get_random_color()
        background = Image.new("RGB", (width, height), color1)
        draw = ImageDraw.Draw(background)

        if gradient_type == "vertical":
            for y in range(height):
                ratio = y / height
                r = int(color1[0] * (1 - ratio) + color2[0] * ratio)
                g = int(color1[1] * (1 - ratio) + color2[1] * ratio)
                b = int(color1[2] * (1 - ratio) + color2[2] * ratio)
                draw.line([(0, y), (width, y)], fill=(r, g, b))
        elif gradient_type == "horizontal":
            for x in range(width):
                ratio = x / width
                r = int(color1[0] * (1 - ratio) + color2[0] * ratio)
                g = int(color1[1] * (1 - ratio) + color2[1] * ratio)
                b = int(color1[2] * (1 - ratio) + color2[2] * ratio)
                draw.line([(x, 0), (x, height)], fill=(r, g, b))
        else:
            center_x, center_y = width // 2, height // 2
            max_radius = math.sqrt(center_x**2 + center_y**2)
            for y in range(height):
                for x in range(width):
                    distance = math.sqrt((x - center_x)**2 + (y - center_y)**2)
                    ratio = min(distance / max_radius, 1.0)
                    r = int(color1[0] * (1 - ratio) + color2[0] * ratio)
                    g = int(color1[1] * (1 - ratio) + color2[1] * ratio)
                    b = int(color1[2] * (1 - ratio) + color2[2] * ratio)
                    draw.point((x, y), fill=(r, g, b))

        for _ in range(random.randint(20, 50)):
            shape_type = random.choice(["circle", "rectangle", "line", "polygon"])
            x = random.randint(0, width)
            y = random.randint(0, height)
            size = random.randint(50, 300)
            color = self.get_random_color()
            alpha = random.randint(20, 100)

            if shape_type == "circle":
                draw.ellipse(
                    [x - size, y - size, x + size, y + size],
                    fill=(*color, alpha) if background.mode == "RGBA" else color
                )
            elif shape_type == "rectangle":
                draw.rectangle(
                    [x - size, y - size, x + size, y + size],
                    fill=(*color, alpha) if background.mode == "RGBA" else color
                )
            elif shape_type == "line":
                x2, y2 = random.randint(0, width), random.randint(0, height)
                draw.line(
                    [(x, y), (x2, y2)],
                    fill=(*color, alpha) if background.mode == "RGBA" else color,
                    width=random.randint(1, 10)
                )
            elif shape_type == "polygon":
                points = [
                    (x + random.randint(-size, size), y + random.randint(-size, size))
                    for _ in range(random.randint(3, 6))
                ]
                draw.polygon(
                    points,
                    fill=(*color, alpha) if background.mode == "RGBA" else color
                )

        if random.random() > 0.3:
            for _ in range(random.randint(50, 200)):
                x = random.randint(0, width)
                y = random.randint(0, height)
                draw.ellipse(
                    [x - 5, y - 5, x + 5, y + 5],
                    fill=self.get_random_color()
                )

        return background

    def calculate_random_rows(self, num_images):
        rows = []
        remaining = num_images
        min_rows = max(2, (num_images + 5) // 6)
        
        if num_images <= 6:
            if num_images in [1,2,3]:
                return [num_images]
            elif num_images == 4:
                return [2, 2]
            elif num_images == 5:
                return random.choice([[3, 2], [3, 2]])
            elif num_images == 6:
                return random.choice([[3, 3], [4, 2], [2, 4]])
                
        while remaining > 0:
            if remaining <= 6 and len(rows) >= min_rows - 1:
                if remaining >= 2:
                    rows.append(remaining)
                break
            max_possible = min(6, remaining)
            min_possible = 3 if remaining > 6 else max(2, remaining)
            count = random.randint(min_possible, max_possible)
            
            rows.append(count)
            remaining -= count

        if rows and rows[-1] == 1 and len(rows) > 1:
            rows[-2] -= 1
            rows[-1] += 1

        rows = [r for r in rows if r > 0]

        total = sum(rows)
        if total < num_images and rows:
            rows[-1] += num_images - total
            while rows[-1] > 6:
                new_row = min(6, rows[-1] - 3)
                rows.append(new_row)
                rows[-2] -= (rows[-1] - (rows[-1] - 3))
                rows[-1] = rows[-1] - new_row

        if rows and rows[-1] < 2 and len(rows) > 1:
            rows[-2] -= 1
            rows[-1] += 1

        rows = [r for r in rows if r > 0]

        return rows

    async def create_collage(self):
        if not self.image_list:
            raise ValueError("At least one image is required to create a collage")

        images = []
        for image_path in self.image_list:
            with Image.open(image_path) as source:
                images.append(source.convert("RGB"))
        random.shuffle(images)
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
                bordered = ImageOps.expand(resized, border=self.image_border, fill="white")
                background.paste(bordered, (x_offset, y_offset))
                x_offset += new_w + self.image_spacing
            y_offset += row_height + self.image_spacing

        background.save(self.output_path, format="PNG", quality=95)