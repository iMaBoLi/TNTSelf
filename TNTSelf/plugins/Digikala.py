from TNTSelf import client
from telethon.tl.types import InputMediaPhoto
from telethon.tl.types import InputSingleMedia
import requests
import os

__INFO__ = {
    "Category": "Usage",
    "Name": "Digikala",
    "Info": {
        "Help": "To Search Within Digikala Website",
        "Commands": {
            "{CMD}DigiSearch <query>": {
                "Help": "Search On Digikala",
                "Input": {
                    "<query>": "Search Query",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

# استرینگ‌های ثابت
STRINGS = {
    "wait": "لطفاً صبر کنید، در حال جستجو هستم...",
    "not_found": "محصولی برای جستجوی `{}` پیدا نشد!",
    "product_info": """
**عنوان محصول:** [{}]({})
**قیمت:** `{} تومان`
**امتیاز:** `{}` 
**تعداد نظرات:** `{}`
    """,
}

# هندل کردن دستور DigiSearch
@client.Command(command="/DigiSearch (.+)")
async def digikala_search(event):
    query = event.pattern_match.group(1).strip()
    await event.reply(STRINGS["wait"])  # پیام انتظار
    search_url = f"https://api.digikala.com/v1/search/?q={query}"

    try:
        # دریافت اطلاعات از دیجی‌کالا
        response = requests.get(search_url).json()
        products = response.get("data", {}).get("products", [])
    except Exception as e:
        return await event.reply(f"خطا در ارتباط با دیجی‌کالا: {e}")

    # بررسی اینکه محصولی پیدا شده باشد
    if not products:
        return await event.reply(STRINGS["not_found"].format(query))

    # لیست محصولات برای ارسال
    medias = []
    for product in products[:5]:  # نمایش حداکثر 5 محصول
        try:
            title = product.get("title_fa", "نامشخص")
            price = product.get("price", {}).get("selling_price", "نامشخص")
            rating = product.get("rating", {}).get("rate", "نامشخص")
            reviews = product.get("review_count", "نامشخص")
            product_url = "https://www.digikala.com" + product.get("url", {}).get("uri", "")

            # لینک تصویر محصول
            image_url = product.get("images", {}).get("main", {}).get("url", None)
            if not image_url:
                continue  # اگر تصویری موجود نباشد از حلقه رد می‌شود

            # دانلود تصویر
            image_path = f"{title[:10]}.jpg"
            with open(image_path, "wb") as f:
                f.write(requests.get(image_url).content)

            # آپلود تصویر به تلگرام
            file = await event.client.upload_file(image_path)

            # اضافه کردن به لیست مدیاها
            caption = STRINGS["product_info"].format(title, product_url, price, rating, reviews)
            medias.append(InputSingleMedia(media=file, message=caption))

            # حذف فایل موقت
            os.remove(image_path)

        except Exception as e:
            print(f"مشکل در پردازش محصول: {e}")
            continue

    # ارسال مدیاها به صورت آلبوم
    if medias:
        await event.client.send_file(event.chat_id, medias)
    else:
        await event.reply(STRINGS["not_found"].format(query))