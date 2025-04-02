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

STRINGS = {
    "not": "**{STR} The Digikala Product For** ( `{}` ) **Is Not Found!**",
    "caption": "**{STR} Product:** ( [{}]({}) )\n\n**{STR} Price:** ( `{}` )\n**{STR} Rating:** ( `{}` )\n**{STR} Reviews:** ( `{}` )",
}

@client.Command(command="DigiSearch (.*)")
async def digikalasearch(event):
    await event.edit(client.STRINGS["wait"])
    query = str(event.pattern_match.group(1))[:70]
    search_url = f"https://api.digikala.com/v1/search/?q={query}"
    try:
        results = requests.get(search_url).json()
        items = results["data"]["products"]
    except Exception as e:
        await event.edit(f"خطا در دسترسی به اطلاعات دیجی‌کالا: {e}")
        return

    # بررسی اینکه آیتمی از API دریافت شده باشد.
    if not items:
        return await event.edit(client.getstrings(STRINGS)["not"].format(query))

    medias = []
    photos = []

    for item in items[:5]:
        title = item.get("title_fa", "Unknown Title")
        price = item.get("price", {}).get("selling_price", "Unknown Price")
        rating = item.get("rating", {}).get("rate", "No Rating")
        review_count = item.get("review_count", "No Reviews")
        product_url = item.get("url", {}).get("uri", "")
        product_url = "https://www.digikala.com" + product_url
        caption = client.getstrings(STRINGS)["caption"].format(title, product_url, price, rating, review_count)

        # لینک تصویر اصلی محصول
        photourl = item.get("images", {}).get("main", {}).get("url")
        if not photourl:
            continue  # اگر عکسی موجود نیست، این محصول را رد کن

        # دانلود عکس
        try:
            phfile = event.client.PATH + str(item.get("id", "DigiProduct")) + ".jpg"
            photo = await client.functions.download_file(photourl[0], phfile)
            photos.append(photo)  # اضافه کردن تصویر به لیست فایل‌های محلی
        except Exception as e:
            print(f"خطا در دانلود عکس: {e}")
            continue

        # آپلود فایل به تلگرام
        try:
            file = await event.client.upload_file(photo)
        except Exception as e:
            print(f"خطا در آپلود فایل تلگرام: {e}")
            continue

        # اطمینان از معتبر بودن فایل و مقدار InputSingleMedia
        if file and hasattr(file, 'id'):
            medias.append(InputSingleMedia(media=InputMediaPhoto(file), message=caption))
    
    # حذف فایل‌های خالی در لیست & ارسال فایل‌ها
    medias = [m for m in medias if m and m.media]
    await event.reply(str(medias[0]))
    if medias:
        try:
            await event.client.send_file(event.chat_id, file=medias)
        except Exception as e:
            await event.edit(f"خطا در ارسال فایل‌ها: {e}")
        finally:
            # پاک کردن تصاویر دانلود شده
            for photo in photos:
                os.remove(photo)
    else:
        # اگر مدیا موجود نباشد
        await event.edit(client.getstrings(STRINGS)["not"].format(query))