from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
import arabic_reshaper
from bidi.algorithm import get_display

# تابع متن فارسی
def fa(text):
    return get_display(arabic_reshaper.reshape(text))

# ثبت فونت فارسی (Vazir.ttf باید کنار فایل باشه)
pdfmetrics.registerFont(TTFont("Vazir", "Vazir.ttf"))

# فایل خروجی
pdf_file = "FullBody_Workout_AllInOne.pdf"

# استایل‌ها
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="Persian", fontName="Vazir", fontSize=13, alignment=1))
styles.add(ParagraphStyle(name="PersianTitle", fontName="Vazir", fontSize=18, alignment=1, textColor=colors.HexColor("#1A5276")))

elements = []

# رنگ‌ها برای ردیف‌ها
row_colors = [colors.HexColor("#FADBD8"), colors.HexColor("#D6EAF8"),
              colors.HexColor("#D5F5E3"), colors.HexColor("#FCF3CF"),
              colors.HexColor("#F5EEF8"), colors.HexColor("#EAEDED")]

# داده تمرینی
workouts = {
    "🏋️‍♂️ پا (Lower Body)": [
        [fa("حرکت"), fa("عضله هدف"), fa("ست"), fa("تکرار"), fa("استراحت ست"), fa("استراحت حرکت")],
        [fa("پرس پا"), fa("چهارسر + پشت ران + باسن"), "4", "10-12", fa("90 ثانیه"), fa("2 دقیقه")],
        [fa("اسکوات هالتر"), fa("چهارسر + باسن"), "4", "8-10", fa("90 ثانیه"), fa("2 دقیقه")],
        [fa("جلو پا دستگاه"), fa("چهارسر ران"), "4", "12-14", fa("60 ثانیه"), fa("90 ثانیه")],
        [fa("پشت پا دستگاه"), fa("همسترینگ"), "4", "10-12", fa("60 ثانیه"), fa("90 ثانیه")],
        [fa("لانج دمبل"), fa("چهارسر + باسن"), "3", "12-12", fa("60 ثانیه"), fa("90 ثانیه")],
        [fa("ساق پا ایستاده"), fa("ساق پا"), "4", "15-20", fa("45 ثانیه"), fa("60 ثانیه")],
    ],
    "💪 سینه و جلو بازو (Chest & Biceps)": [
        [fa("حرکت"), fa("عضله هدف"), fa("ست"), fa("تکرار"), fa("استراحت ست"), fa("استراحت حرکت")],
        [fa("پرس سینه دمبل"), fa("سینه میانی"), "4", "8-10", fa("90 ثانیه"), fa("2 دقیقه")],
        [fa("پرس بالا سینه هالتر"), fa("سینه بالایی"), "4", "8-10", fa("90 ثانیه"), fa("2 دقیقه")],
        [fa("فلای دمبل تخت"), fa("سینه داخلی"), "3", "12-14", fa("60 ثانیه"), fa("90 ثانیه")],
        [fa("جلو بازو دمبل تناوبی"), fa("جلو بازو"), "4", "10-12", fa("60 ثانیه"), fa("90 ثانیه")],
        [fa("جلو بازو هالتر"), fa("جلو بازو"), "3", "8-10", fa("60 ثانیه"), fa("90 ثانیه")],
        [fa("جلو بازو لاری"), fa("جلو بازو ایزوله"), "3", "10-12", fa("60 ثانیه"), fa("90 ثانیه")],
    ],
    "🏋️ پشت و پشت بازو (Back & Triceps)": [
        [fa("حرکت"), fa("عضله هدف"), fa("ست"), fa("تکرار"), fa("استراحت ست"), fa("استراحت حرکت")],
        [fa("زیربغل سیمکش"), fa("پشت پهن"), "4", "10-12", fa("90 ثانیه"), fa("2 دقیقه")],
        [fa("بارفیکس"), fa("پشت + جلو بازو"), "3", "تا ناتوانی", fa("90 ثانیه"), fa("2 دقیقه")],
        [fa("ددلیفت نیمه"), fa("پشت + فیله"), "4", "8-10", fa("2 دقیقه"), fa("2 دقیقه")],
        [fa("پشت بازو سیمکش"), fa("پشت بازو"), "4", "10-12", fa("60 ثانیه"), fa("90 ثانیه")],
        [fa("دیپ پشت بازو"), fa("پشت بازو"), "3", "تا ناتوانی", fa("60 ثانیه"), fa("90 ثانیه")],
        [fa("پشت بازو هالتر خوابیده"), fa("پشت بازو بلند"), "3", "10-12", fa("60 ثانیه"), fa("90 ثانیه")],
    ],
    "🔥 شکم و کور (Abs & Core)": [
        [fa("حرکت"), fa("ست"), fa("تکرار"), fa("استراحت ست"), fa("استراحت حرکت")],
        [fa("کرانچ"), "4", "12-15", fa("30 ثانیه"), fa("60 ثانیه")],
        [fa("زیر شکم خلبانی"), "4", "12-15", fa("30 ثانیه"), fa("60 ثانیه")],
        [fa("کرانچ ضربدری"), "3", "12-14", fa("30 ثانیه"), fa("60 ثانیه")],
        [fa("پلانک معمولی"), "3", fa("30-60 ثانیه"), fa("30 ثانیه"), fa("60 ثانیه")],
        [fa("پلانک پهلو"), "3", fa("30-45 ثانیه"), fa("30 ثانیه"), fa("60 ثانیه")],
        [fa("چرخش روسی"), "3", "15-20", fa("30 ثانیه"), fa("60 ثانیه")],
    ]
}

# ساخت همه‌ی جدول‌ها پشت سر هم
for title, data in workouts.items():
    elements.append(Spacer(1, 18))  # فاصله قبل از هر عنوان
    elements.append(Paragraph(fa(title), styles["PersianTitle"]))
    elements.append(Spacer(1, 12))  # فاصله بین عنوان و جدول

    # جدول
    table = Table(data, colWidths=[120, 150, 50, 70, 80, 90], rowHeights=28)  # ارتفاع ردیف‌ها بیشتر شد
    style = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1A5276")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("FONTNAME", (0, 0), (-1, -1), "Vazir"),
        ("FONTSIZE", (0, 0), (-1, -1), 13),
        ("GRID", (0, 0), (-1, -1), 0.8, colors.black),
    ])
    # رنگ متفاوت برای هر ردیف
    for i in range(1, len(data)):
        style.add("BACKGROUND", (0, i), (-1, i), row_colors[i % len(row_colors)])
    table.setStyle(style)

    elements.append(table)

# ساخت PDF
doc = SimpleDocTemplate(pdf_file, pagesize=A4)
doc.build(elements)

print("✅ PDF ساخته شد:", pdf_file)