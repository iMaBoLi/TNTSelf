from PIL import Image, ImageDraw, ImageFont
from datetime import date

CUSTOM_FONT_PATH = ""
TITLE_TEXT = "Workout Schedule"
SUBTITLE_TEXT = f"Training Program - {date.today().strftime('%b %d, %Y')}"

# 4 columns × 11 rows
schedule = {
    "Day 1": [
        "ساعد مچ هالتر | 4x12",
        "Incline Dumbbell | 3x10",
        "Cable Fly | 3x15",
        "Biceps Curl | 4x10",
        "Push Ups | 3x20",
        "Bench Dip | 3x15",
        "Hammer Curl | 3x12",
        "Plank | 3x60s",
        "Sit Ups | 3x20",
        "Burpees | 3x12",
        "Rest"
    ],
    "Day 2": [
        "Squat | 5x5",
        "Lunge | 3x12",
        "Leg Press | 4x12",
        "Calf Raise | 4x15",
        "Step Up | 3x12",
        "Leg Curl | 3x12",
        "Leg Extension | 3x12",
        "Wall Sit | 3x45s",
        "Hip Thrust | 4x10",
        "Jump Squat | 3x12",
        "Rest"
    ],
    "Day 3": [
        "Deadlift | 5x5",
        "Pull Up | 4x10",
        "Barbell Row | 4x12",
        "Triceps Pushdown | 3x12",
        "Lat Pulldown | 3x12",
        "Chin Up | 3x8",
        "Face Pull | 3x12",
        "Back Extension | 3x15",
        "Dips | 3x12",
        "Farmer Walk | 3x30s",
        "Rest"
    ],
    "Day 4": [
        "Shoulder Press | 4x10",
        "Lateral Raise | 3x12",
        "Shrugs | 4x15",
        "Front Raise | 3x12",
        "Arnold Press | 3x10",
        "Upright Row | 3x12",
        "Reverse Fly | 3x12",
        "Push Press | 3x8",
        "Handstand Hold | 3x30s",
        "Side Plank | 3x30s",
        "Rest"
    ]
}

W, H = 2000, 1400
MARGIN = 80
TITLE_AREA = 160
COL_GAP, ROW_GAP = 20, 20  # bigger gaps
RADIUS = 15

BG_COLOR = (28, 32, 48)
HEADER_FILL = (220, 235, 255)
CELL_FILL = (245, 250, 255)
TEXT = (20, 25, 35)
TITLE_COLOR = (255, 255, 255)

def load_font(size, bold=False):
    if CUSTOM_FONT_PATH:
        return ImageFont.truetype(CUSTOM_FONT_PATH, size=size)
    return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size=size)

title_font = load_font(70, bold=True)
subtitle_font = load_font(32)
header_font = load_font(34, bold=True)
cell_font = load_font(28)

img = Image.new("RGB", (W, H), BG_COLOR)
draw = ImageDraw.Draw(img)

draw.text((MARGIN, MARGIN), TITLE_TEXT, font=title_font, fill=TITLE_COLOR)
draw.text((MARGIN, MARGIN + 80), SUBTITLE_TEXT, font=subtitle_font, fill=(200, 210, 230))

days = list(schedule.keys())
max_rows = 11

# uniform widths/heights
col_width = (W - 2*MARGIN - (len(days)-1)*COL_GAP) // len(days)
row_height = (H - MARGIN - TITLE_AREA - (max_rows+1)*ROW_GAP) // (max_rows+1)

x_positions = [MARGIN + i*(col_width+COL_GAP) for i in range(len(days)+1)]
y_positions = [MARGIN + TITLE_AREA + i*(row_height+ROW_GAP) for i in range(max_rows+2)]

# draw table
for c, day in enumerate(days):
    x0, x1 = x_positions[c], x_positions[c]+col_width

    # header
    y0, y1 = y_positions[0], y_positions[1]
    draw.rounded_rectangle((x0, y0, x1, y1), radius=RADIUS, fill=HEADER_FILL)
    tw = draw.textlength(day, font=header_font)
    th = header_font.getbbox(day)[3]
    draw.text((x0+(col_width-tw)/2, y0+(row_height-th)/2), day, font=header_font, fill=TEXT)

    # rows
    for r in range(max_rows):
        y0, y1 = y_positions[r+1], y_positions[r+2]
        draw.rounded_rectangle((x0, y0, x1, y1), radius=RADIUS, fill=CELL_FILL)

        if r < len(schedule[day]):
            ex = schedule[day][r]
            parts = [p.strip() for p in ex.split("|")]

            if len(parts) == 2:
                top_text, bottom_text = parts
                line_y = (y0+y1)//2
                draw.line((x0+10, line_y, x1-10, line_y), fill=(180,180,180), width=1)

                tw = draw.textlength(top_text, font=cell_font)
                th = cell_font.getbbox(top_text)[3]
                draw.text((x0+(col_width-tw)/2, y0+(line_y-y0-th)/2), top_text, font=cell_font, fill=TEXT)

                tw = draw.textlength(bottom_text, font=cell_font)
                th = cell_font.getbbox(bottom_text)[3]
                draw.text((x0+(col_width-tw)/2, line_y+(y1-line_y-th)/2), bottom_text, font=cell_font, fill=TEXT)
            else:
                text = parts[0]
                tw = draw.textlength(text, font=cell_font)
                th = cell_font.getbbox(text)[3]
                draw.text((x0+(col_width-tw)/2, y0+(row_height-th)/2), text, font=cell_font, fill=TEXT)

img.save("workout_schedule_4x11.png")
print("✅ Image saved: workout_schedule_4x11.png")