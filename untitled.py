from PIL import Image, ImageDraw, ImageFont
from datetime import date

CUSTOM_FONT_PATH = ""
TITLE_TEXT = "My Workout Plan"
SUBTITLE_TEXT = f"Week of {date.today().strftime('%b %d, %Y')}"

schedule = {
    "Monday":    ["Chest Press | 4x12", "Incline Dumbbell | 3x10", "Cable Fly | 3x15", "Biceps Curl | 4x10"],
    "Tuesday":   ["Squat | 5x5", "Lunge | 3x12", "Leg Press | 4x12", "Calf Raise | 4x15"],
    "Wednesday": ["Rest"],
    "Thursday":  ["Deadlift | 5x5", "Pull Up | 4x10", "Barbell Row | 4x12", "Triceps Pushdown | 3x12"],
    "Friday":    ["Shoulder Press | 4x10", "Lateral Raise | 3x12", "Shrugs | 4x15"],
    "Saturday":  ["Running | 30m", "Jump Rope | 10m", "Crunch | 3x20"],
    "Sunday":    ["Rest"]
}

W, H = 1600, 1000
MARGIN = 60
TITLE_AREA = 140
COL_GAP, ROW_GAP = 8, 8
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

title_font = load_font(60, bold=True)
subtitle_font = load_font(28)
header_font = load_font(28, bold=True)
cell_font = load_font(24)

img = Image.new("RGB", (W, H), BG_COLOR)
draw = ImageDraw.Draw(img)

draw.text((MARGIN, MARGIN), TITLE_TEXT, font=title_font, fill=TITLE_COLOR)
draw.text((MARGIN, MARGIN + 70), SUBTITLE_TEXT, font=subtitle_font, fill=(200, 210, 230))

days = list(schedule.keys())
max_rows = max(len(v) for v in schedule.values())

col_widths = []
row_heights = []

for day in days:
    max_w = draw.textlength(day, font=header_font)
    for ex in schedule[day]:
        parts = ex.split("|")
        for p in parts:
            w = draw.textlength(p.strip(), font=cell_font)
            if w > max_w:
                max_w = w
    col_widths.append(max_w + 40)

for r in range(max_rows):
    max_h = header_font.getbbox("Ag")[3]
    for d in days:
        if r < len(schedule[d]):
            parts = schedule[d][r].split("|")
            for p in parts:
                h = cell_font.getbbox(p.strip())[3]
                if h > max_h:
                    max_h = h
    row_heights.append(max_h * 2 + 30)

table_x0 = MARGIN
table_y0 = MARGIN + TITLE_AREA

x_positions = [table_x0]
for w_col in col_widths:
    x_positions.append(x_positions[-1] + w_col + COL_GAP)

y_positions = [table_y0]
for h_row in row_heights:
    y_positions.append(y_positions[-1] + h_row + ROW_GAP)

# ---- رسم جدول ----
for c, day in enumerate(days):
    x0, x1 = x_positions[c], x_positions[c+1]

    # Header cell
    y0, y1 = y_positions[0], y_positions[1]
    draw.rounded_rectangle((x0, y0, x1, y1), radius=RADIUS, fill=HEADER_FILL)
    tw = draw.textlength(day, font=header_font)
    th = header_font.getbbox(day)[3]
    draw.text((x0 + (x1-x0-tw)/2, y0 + (y1-y0-th)/2), day, font=header_font, fill=TEXT)

    # Data cells
    for r in range(max_rows):
        y0, y1 = y_positions[r+1], y_positions[r+2] if (r+2) <= len(y_positions)-1 else y_positions[-1]

        if r < len(schedule[day]):
            ex = schedule[day][r]
            parts = [p.strip() for p in ex.split("|")]
        else:
            parts = []

        draw.rounded_rectangle((x0, y0, x1, y1), radius=RADIUS, fill=CELL_FILL)

        if parts:
            if len(parts) == 2:
                top_text, bottom_text = parts
                line_y = (y0+y1)//2
                draw.line((x0+10, line_y, x1-10, line_y), fill=(180,180,180), width=1)

                tw = draw.textlength(top_text, font=cell_font)
                th = cell_font.getbbox(top_text)[3]
                draw.text((x0+(x1-x0-tw)/2, y0+(line_y-y0-th)/2), top_text, font=cell_font, fill=TEXT)

                tw = draw.textlength(bottom_text, font=cell_font)
                th = cell_font.getbbox(bottom_text)[3]
                draw.text((x0+(x1-x0-tw)/2, line_y+(y1-line_y-th)/2), bottom_text, font=cell_font, fill=TEXT)
            else:
                text = parts[0]
                tw = draw.textlength(text, font=cell_font)
                th = cell_font.getbbox(text)[3]
                draw.text((x0+(x1-x0-tw)/2, y0+(y1-y0-th)/2), text, font=cell_font, fill=TEXT)

img.save("my_dynamic_workout_plan.png")
print("✅ Image saved: my_dynamic_workout_plan.png")