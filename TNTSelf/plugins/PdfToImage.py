from TNTSelf import client
import fitz
import asyncio
import os

__INFO__ = {
    "Category": "Usage",
    "Name": "PDF To Image",
    "Info": {
        "Help": "To Converting PDF Files To Image And Extract Texts!",
        "Commands": {
            "{CMD}PDFToImage":  {
                "Help": "To Convert PDF To Image",
                "Reply": ["PDF File"],
            },
            "{CMD}PDFToText <Page>":  {
                "Help": "To Extract PDF Page To Text",
                "Reply": ["PDF File"],
                "Input": {
                    "<Page>": "Page Number",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "converting": "**{STR} Converting PDF File To Images ...**\n\n**{STR} Pages:** ( `{}` )",
    "converted": "**{STR} The PDF File Converted To Images!**",
    "extracting": "**{STR} Extracting PDF Page** ( `{}` ) **Text ...**",
    "extracted": "**{STR} The Text Of Page** ( `{}` ) **For PDF File:**\n\n`{}`",
}

@client.Command(command="PDFToImage")
async def pdftoimage(event):
    await event.edit(client.STRINGS["wait"])
    asyncio.create_task(pdftoimage_convert(event))

async def pdftoimage_convert(event):
    if reply:= event.checkReply(["PDF File"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    callback = event.progress(download=True)
    pdf_path = await event.client.fast.download(event.reply_message, progress_callback=callback)
    doc = fitz.open(pdf_path)
    await event.edit(client.getstrings(STRINGS)["converting"].format(len(doc)))
    images = []
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        mat = fitz.Matrix(7, 7)
        pix = page.get_pixmap(matrix=mat)
        filename = pdf_path.split(".")[-2]
        imgname = f"PDF_{filename[:8]}_{page_num + 1}.jpg"
        img_path = os.path.join(event.client.PATH, imgname)
        pix.save(img_path)
        images.append(img_path)
        if len(images) >= 9:
            caption = client.getstrings(STRINGS)["converted"]
            await event.respond(caption, file=images)
            for ph in images:
                os.remove(ph)
            images = []
    if images:
        caption = client.getstrings(STRINGS)["converted"]
        await event.respond(caption, file=images)
        for ph in images:
            os.remove(ph)
    os.remove(pdf_path)
    await event.delete()

@client.Command(command="PDFToText (\d*)")
async def pdftotext(event):
    await event.edit(client.STRINGS["wait"])
    asyncio.create_task(pdftotext_convert(event))

async def pdftotext_convert(event):
    if reply:= event.checkReply(["PDF File"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    page = int(event.pattern_match.group(1))
    callback = event.progress(download=True)
    pdf_path = await event.client.fast.download(event.reply_message, progress_callback=callback)
    doc = fitz.open(pdf_path)
    page = page if page < len(doc) else len(doc)
    await event.edit(client.getstrings(STRINGS)["extracting"].format(page))
    pagecontent = doc.load_page(page - 1)
    pdftext = pagecontent.get_text()
    await event.edit(client.getstrings(STRINGS)["extracted"].format(page, pdftext))
    os.remove(pdf_path)