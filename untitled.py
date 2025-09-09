from PIL import Image, ImageDraw, ImageFont
from datetime import date

CUSTOM_FONT_PATH = ""
TITLE_TEXT = "Workout Schedule"
SUBTITLE_TEXT = f"Training Program - {date.today().strftime('%b %d, %Y')}"

schedule = {
    "Day 1": [
        ("Chest Press", "4 Sets", "12-12-12-15"),
        ("Incline Dumbbell", "3 Sets", "10-10-10"),
        ("Cable Fly", "3 Sets", "15-15-15"),
        ("Biceps Curl", "4 Sets", "10-10-10-10"),
        ("Push Ups", "3 Sets", "20-20-20"),
        ("Bench Dip", "3 Sets", "15-15-15"),
        ("Hammer Curl", "3 Sets", "12-12-12"),
        ("Plank", "3 Sets", "60s-60s-60s"),
        ("Sit Ups", "3 Sets", "20-20-20"),
        ("Burpees", "3 Sets", "12-12-12"),
        ("Rest", "", "")
    ],
    "Day 2": [
        ("Squat", "5 Sets", "5-5-5-5-5"),
        ("Lunge", "3 Sets", "12-12-12"),
        ("Leg Press", "4 Sets", "12-12-12-12"),
        ("Calf Raise", "4 Sets", "15-15-15-15"),
        ("Step Up", "3 Sets", "12-12-12"),
        ("Leg Curl", "3 Sets", "12-12-12"),
        ("Leg Extension", "3 Sets", "12-12-12"),
        ("Wall Sit", "3 Sets", "45s-45s-45s"),
        ("Hip Thrust", "4 Sets", "10-10-10-10"),
        ("Jump Squat", "3 Sets", "12-12-12"),
        ("Rest", "", "")
    ],
    "Day 3": [
        ("Deadlift", "5 Sets", "5-5-5-5-5"),
        ("Pull Up", "4 Sets", "10-10-10-10"),
        ("Barbell Row", "4 Sets", "12-12-12-12"),
        ("Triceps Pushdown", "3 Sets", "12-12-12"),
        ("Lat Pulldown", "3 Sets", "12-12-12"),
        ("Chin Up", "3 Sets", "8-8-8"),
        ("Face Pull", "3 Sets", "12-12-12"),
        ("Back Extension", "3 Sets", "15-15-15"),
        ("Dips", "3 Sets", "12-12-12"),
        ("Farmer Walk", "3 Sets", "30s-30s-30s"),
        ("Rest", "", "")
    ],
    "Day 4": [
        ("Shoulder Press", "4 Sets", "10-10-10-10"),
        ("Lateral Raise", "3 Sets", "12-12-12"),
        ("Shrugs", "4 Sets", "15-15-15-15"),
        ("Front Raise", "3 Sets", "12-12-12"),
        ("Arnold Press", "3 Sets", "10-10-10"),
        ("Upright Row", "3 Sets", "12-12-12"),
        ("Reverse Fly", "3 Sets", "12-12-12"),
        ("Push Press", "3 Sets", "8-8-8"),
        ("Handstand Hold", "3 Sets", "30s-30s-30s"),
        ("Side Plank", "3 Sets", "30s-30s-30s"),
        ("Rest", "", "")
    ]
}

# افزایش اندازه تصویر و فاصله بین ردیف‌ها
W, H = 3000, 2200
MARGIN = 100
TITLE_AREA = 200
COL_GAP, ROW_GAP = 25, 60  # فاصله بین ستون‌ها و ردیف‌ها
RADIUS = 20

BG_COLOR = (28, 32, 48)
HEADER_FILL = (220, 235, 255)
TEXT = (20, 25, 35)
TITLE_COLOR = (255, 255, 255)
LINE_COLOR = (180, 180, 180)

colors = [
    (255, 179, 186), (255, 223, 186), (255, 255, 186),
    (186, 255, 201), (186, 225, 255), (255, 186, 255),
    (200, 200, 200), (170, 220, 180), (200, 180, 220),
    (255, 200, 200), (200, 255, 200)
]

def load_font(size, bold=False):
    if CUSTOM_FONT_PATH:
        return ImageFont.truetype(CUSTOM_FONT_PATH, size=size)
    return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size=size)

# فونت‌ها بزرگ‌تر
title_font = load_font(100, bold=True)
subtitle_font = load_font(48)
header_font = load_font(48, bold=True)
cell_font = load_font(36)

img = Image.new("RGB", (W, H), BG_COLOR)
draw = ImageDraw.Draw(img)

draw.text((MARGIN, MARGIN), TITLE_TEXT, font=title_font, fill=TITLE_COLOR)
draw.text((MARGIN, MARGIN + 100), SUBTITLE_TEXT, font=subtitle_font, fill=(200, 210, 230))

days = list(schedule.keys())
cols = len(days)
rows = 11

col_width = (W - 2*MARGIN - (cols-1)*COL_GAP) // cols
row_height = (H - MARGIN - TITLE_AREA - (rows+1)*ROW_GAP) // (rows+1)

x_positions = [MARGIN + i*(col_width+COL_GAP) for i in range(cols+1)]
y_positions = [MARGIN + TITLE_AREA + i*(row_height+ROW_GAP) for i in range(rows+2)]

for c, day in enumerate(days):
    x0, x1 = x_positions[c], x_positions[c]+col_width

    # Header
    y0, y1 = y_positions[0], y_positions[1]
    draw.rounded_rectangle((x0, y0, x1, y1), radius=RADIUS, fill=HEADER_FILL)
    tw = draw.textlength(day, font=header_font)
    th = header_font.getbbox(day)[3]
    draw.text((x0+(col_width-tw)/2, y0+(row_height-th)/2), day, font=header_font, fill=TEXT)

    # Rows
    for r in range(rows):
        y0, y1 = y_positions[r+1], y_positions[r+2]
        color = colors[r % len(colors)]
        draw.rounded_rectangle((x0, y0, x1, y1), radius=RADIUS, fill=color)

        if r < len(schedule[day]):
            exercise = schedule[day][r]
            top_text, mid_text, bottom_text = exercise

            line1_y = y0 + (y1-y0)//3
            line2_y = y0 + 2*(y1-y0)//3

            tw = draw.textlength(top_text, font=cell_font)
            th = cell_font.getbbox(top_text)[3]
            draw.text((x0+(col_width-tw)/2, y0+(line1_y-y0-th)/2), top_text, font=cell_font, fill=TEXT)

            draw.line((x0+10, line1_y, x1-10, line1_y), fill=LINE_COLOR, width=2)

            tw = draw.textlength(mid_text, font=cell_font)
            th = cell_font.getbbox(mid_text)[3]
            draw.text((x0+(col_width-tw)/2, line1_y+(line2_y-line1_y-th)/2), mid_text, font=cell_font, fill=TEXT)

            draw.line((x0+10, line2_y, x1-10, line2_y), fill=LINE_COLOR, width=2)

            tw = draw.textlength(bottom_text, font=cell_font)
            th = cell_font.getbbox(bottom_text)[3]
            draw.text((x0+(col_width-tw)/2, line2_y+(y1-line2_y-th)/2), bottom_text, font=cell_font, fill=TEXT)

img.save("workout_schedule_highres.png")
print("✅ Image saved: workout_schedule_highres.png")