"""PC assembly helper: parts catalogue, compatibility checks, automatic and manual builds.

Compatibility data is a curated local catalogue (socket, memory type, size, power).
Live prices come from Torob. GPU and cooler lengths differ between brands, so the
result always asks the user to confirm physical clearance.
"""
import asyncio
import re
import secrets

from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions import httpclient

__NAME__ = "PC Builder"
__INFO__ = {
    "Help": "PC Parts Introduction, Compatible Parts, Step By Step Assembly And Live Prices!",
    "Commands": {
        "{CMD}PCBuild": {"Help": "To Open The Step By Step Builder ( Only Compatible Parts Are Shown )"},
        "{CMD}PCAuto <game|render|office|stream> [low|mid|high]": {"Help": "To Get A Ready Compatible Build"},
        "{CMD}PCParts <cpu|board|ram|gpu|ssd|psu|cooler|case>": {"Help": "To List Parts Of A Category"},
        "{CMD}PCPart <Name>": {"Help": "To Get Information About A Part"},
        "{CMD}PCMatch <Name>": {"Help": "To List Parts Compatible With A Part"},
        "{CMD}PCCheck <Part1> + <Part2> + ...": {"Help": "To Check Compatibility Of Your Parts"},
        "{CMD}PCPrice <Name>": {"Help": "To See Market Prices Of A Part ( Torob )"},
        "{CMD}PCLearn <cpu|board|ram|gpu|ssd|psu|cooler|case|assemble>": {"Help": "To Learn About Parts And Assembly"},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notfound": "**{STR} Part Not Found! Use** `{}`",
    "failed": "**{STR} Could Not Get Prices:** `{}`",
}

# name: (socket, TDP class W, peak W, has iGPU, tier)
CPU = {
    "Ryzen 5 5600": ("AM4", 65, 90, False, 1), "Ryzen 5 5600G": ("AM4", 65, 90, True, 1),
    "Ryzen 7 5700X": ("AM4", 65, 90, False, 2), "Ryzen 7 5800X3D": ("AM4", 105, 140, False, 2),
    "Ryzen 5 7600": ("AM5", 65, 90, True, 2), "Ryzen 7 7700": ("AM5", 65, 90, True, 2),
    "Ryzen 7 7800X3D": ("AM5", 120, 120, True, 3), "Ryzen 7 9800X3D": ("AM5", 120, 160, True, 3),
    "Ryzen 9 7950X": ("AM5", 170, 230, True, 3), "Ryzen 9 9950X": ("AM5", 170, 230, True, 3),
    "Core i3-12100F": ("LGA1700", 58, 89, False, 1), "Core i5-12400F": ("LGA1700", 65, 117, False, 1),
    "Core i5-13400": ("LGA1700", 65, 148, True, 2), "Core i5-14600K": ("LGA1700", 125, 181, True, 2),
    "Core i7-14700K": ("LGA1700", 125, 253, True, 3), "Core i9-14900K": ("LGA1700", 125, 253, True, 3),
    "Core Ultra 5 245K": ("LGA1851", 125, 159, True, 2), "Core Ultra 7 265K": ("LGA1851", 125, 250, True, 3),
}
# name: (socket, memory, form factor, tier, note)
BOARD = {
    "A520M": ("AM4", "DDR4", "mATX", 1, "No CPU Overclocking"),
    "B550M": ("AM4", "DDR4", "mATX", 2, "CPU And Memory Overclocking"),
    "B550": ("AM4", "DDR4", "ATX", 2, "CPU And Memory Overclocking"),
    "A620M": ("AM5", "DDR5", "mATX", 1, "Entry AM5"),
    "B650M": ("AM5", "DDR5", "mATX", 2, "Memory And CPU Overclocking"),
    "B650": ("AM5", "DDR5", "ATX", 2, "Memory And CPU Overclocking"),
    "X870": ("AM5", "DDR5", "ATX", 3, "USB4 And PCIe 5.0"),
    "H610M DDR4": ("LGA1700", "DDR4", "mATX", 1, "No Overclocking"),
    "B760M DDR4": ("LGA1700", "DDR4", "mATX", 2, "Memory Overclocking"),
    "B760 DDR5": ("LGA1700", "DDR5", "ATX", 2, "Memory Overclocking"),
    "Z790 DDR5": ("LGA1700", "DDR5", "ATX", 3, "CPU And Memory Overclocking"),
    "B860M": ("LGA1851", "DDR5", "mATX", 2, "Memory Overclocking"),
    "Z890": ("LGA1851", "DDR5", "ATX", 3, "CPU And Memory Overclocking"),
}
# name: (memory, size GB, tier)
RAM = {
    "16GB (2x8) DDR4-3200": ("DDR4", 16, 1), "32GB (2x16) DDR4-3600": ("DDR4", 32, 2),
    "16GB (2x8) DDR5-5600": ("DDR5", 16, 1), "32GB (2x16) DDR5-6000": ("DDR5", 32, 2),
    "64GB (2x32) DDR5-6000": ("DDR5", 64, 3),
}
# name: (board power W, VRAM GB, tier)
GPU = {
    "Integrated Graphics": (0, 0, 0), "RTX 3050 8GB": (130, 8, 1), "RX 7600": (165, 8, 1),
    "RTX 4060": (115, 8, 1), "RTX 5060": (145, 8, 1), "RX 7700 XT": (245, 12, 2),
    "RTX 4070 Super": (220, 12, 2), "RTX 5070": (250, 12, 2), "RX 9070 XT": (304, 16, 3),
    "RTX 5070 Ti": (300, 16, 3), "RTX 5080": (360, 16, 3), "RTX 4090": (450, 24, 3), "RTX 5090": (575, 32, 3),
}
# name: (interface, size GB, tier)
SSD = {
    "500GB SATA SSD": ("SATA", 500, 1), "1TB NVMe PCIe 3.0": ("NVMe", 1000, 1),
    "1TB NVMe PCIe 4.0": ("NVMe", 1000, 2), "2TB NVMe PCIe 4.0": ("NVMe", 2000, 3),
}
PSU = {"450W 80+ Bronze": 450, "550W 80+ Bronze": 550, "650W 80+ Bronze": 650, "750W 80+ Gold": 750,
       "850W 80+ Gold": 850, "1000W 80+ Gold": 1000, "1200W 80+ Platinum": 1200}
# name: (cooling capacity W, sockets, tier)
ALL_SOCKETS = ("AM4", "AM5", "LGA1700", "LGA1851")
COOLER = {
    "Single Tower Air Cooler": (160, ALL_SOCKETS, 1), "Dual Tower Air Cooler": (230, ALL_SOCKETS, 2),
    "240mm Liquid Cooler": (250, ALL_SOCKETS, 2), "360mm Liquid Cooler": (320, ALL_SOCKETS, 3),
}
# name: (supported boards, tier)
CASE = {
    "mATX Airflow Case": (("mATX",), 1), "ATX Mid Tower Airflow": (("mATX", "ATX"), 2),
    "ATX Full Tower": (("mATX", "ATX"), 3),
}
CATALOG = {"cpu": CPU, "board": BOARD, "gpu": GPU, "ram": RAM, "ssd": SSD, "psu": PSU, "cooler": COOLER, "case": CASE}
ORDER = list(CATALOG)
TITLES = {"cpu": "🧠 CPU", "board": "🔌 Motherboard", "gpu": "🎮 Graphics", "ram": "💾 Memory",
          "ssd": "📀 Storage", "psu": "⚡ Power Supply", "cooler": "❄️ Cooler", "case": "🗄 Case"}

LEARN = {
    "cpu": "**֍ CPU** Runs Every Program. Check Socket (Must Match The Board), Core Count For Rendering, Single Core Speed And Cache (X3D) For Games. K / X Models Can Be Overclocked. F Models Have No Integrated Graphics.",
    "board": "**֍ Motherboard** Connects Everything. Socket Must Match The CPU, Memory Type (DDR4/DDR5) Must Match The RAM, And Its Size (MATX/ATX) Must Fit The Case. Older Boards May Need A BIOS Update For Newer CPUs.",
    "ram": "**֍ RAM** Holds Running Programs. Buy Two Matched Sticks For Dual Channel. 16GB Is Enough For Games, 32GB For Editing. Enable XMP/EXPO In BIOS To Get The Rated Speed.",
    "gpu": "**֍ Graphics Card** Matters Most For Gaming. Check VRAM, Power Draw, Card Length Against The Case And The Power Cables The PSU Provides.",
    "ssd": "**֍ SSD** Makes The System Fast. NVMe Plugs Into The M.2 Slot And Is Faster Than SATA. Install The OS On It.",
    "psu": "**֍ Power Supply** Feeds Every Part. Choose About 30-40% Above The Estimated Draw And Prefer A Known Brand With 80+ Rating.",
    "cooler": "**֍ Cooler** Keeps The CPU From Throttling. Match The Socket And The CPU Power. Check Tower Height Against The Case.",
    "case": "**֍ Case** Must Support The Board Size, GPU Length, Cooler Height And Have Good Airflow (Mesh Front).",
    "assemble": "**֍ Assembly Steps**\n1. Unplug Everything And Touch Bare Metal To Discharge Static.\n2. On The Board: Install CPU (Match The Triangle, No Force), RAM (Slots 2 And 4) And M.2 SSD.\n3. Apply Thermal Paste And Mount The Cooler; Connect CPU_FAN.\n4. Fit The I/O Shield And Standoffs In The Case, Then Screw The Board In.\n5. Install The PSU And Connect 24-pin And CPU 8-pin.\n6. Seat The GPU In The Top X16 Slot And Connect Its Power.\n7. Connect Front Panel, USB, Audio And Fans.\n8. First Boot: Connect The Monitor To The GPU, Update BIOS, Enable XMP/EXPO, Install The OS And Drivers.",
}

AUTO = {
    # use: (low, mid, high) -> cpu, board, gpu, ram, ssd, psu, cooler, case
    "game": (
        ("Core i3-12100F", "H610M DDR4", "RX 7600", "16GB (2x8) DDR4-3200", "1TB NVMe PCIe 3.0", "550W 80+ Bronze", "Single Tower Air Cooler", "mATX Airflow Case"),
        ("Ryzen 5 7600", "B650M", "RTX 5070", "32GB (2x16) DDR5-6000", "1TB NVMe PCIe 4.0", "750W 80+ Gold", "Single Tower Air Cooler", "ATX Mid Tower Airflow"),
        ("Ryzen 7 9800X3D", "X870", "RTX 5080", "32GB (2x16) DDR5-6000", "2TB NVMe PCIe 4.0", "850W 80+ Gold", "360mm Liquid Cooler", "ATX Full Tower"),
    ),
    "render": (
        ("Ryzen 7 5700X", "B550M", "RTX 3050 8GB", "32GB (2x16) DDR4-3600", "1TB NVMe PCIe 3.0", "550W 80+ Bronze", "Single Tower Air Cooler", "mATX Airflow Case"),
        ("Core Ultra 7 265K", "Z890", "RTX 5070", "64GB (2x32) DDR5-6000", "2TB NVMe PCIe 4.0", "850W 80+ Gold", "360mm Liquid Cooler", "ATX Mid Tower Airflow"),
        ("Ryzen 9 9950X", "X870", "RTX 5090", "64GB (2x32) DDR5-6000", "2TB NVMe PCIe 4.0", "1200W 80+ Platinum", "360mm Liquid Cooler", "ATX Full Tower"),
    ),
    "office": (
        ("Ryzen 5 5600G", "A520M", "Integrated Graphics", "16GB (2x8) DDR4-3200", "500GB SATA SSD", "450W 80+ Bronze", "Single Tower Air Cooler", "mATX Airflow Case"),
        ("Core i5-13400", "B760M DDR4", "Integrated Graphics", "16GB (2x8) DDR4-3200", "1TB NVMe PCIe 3.0", "450W 80+ Bronze", "Single Tower Air Cooler", "mATX Airflow Case"),
        ("Ryzen 7 7700", "B650M", "Integrated Graphics", "32GB (2x16) DDR5-6000", "1TB NVMe PCIe 4.0", "550W 80+ Bronze", "Single Tower Air Cooler", "ATX Mid Tower Airflow"),
    ),
    "stream": (
        ("Core i5-12400F", "B760M DDR4", "RTX 4060", "16GB (2x8) DDR4-3200", "1TB NVMe PCIe 3.0", "550W 80+ Bronze", "Single Tower Air Cooler", "mATX Airflow Case"),
        ("Core i5-14600K", "B760 DDR5", "RTX 4070 Super", "32GB (2x16) DDR5-6000", "1TB NVMe PCIe 4.0", "750W 80+ Gold", "Dual Tower Air Cooler", "ATX Mid Tower Airflow"),
        ("Core i7-14700K", "Z790 DDR5", "RTX 5070 Ti", "64GB (2x32) DDR5-6000", "2TB NVMe PCIe 4.0", "850W 80+ Gold", "360mm Liquid Cooler", "ATX Full Tower"),
    ),
}

SESSIONS = {}  # build id -> {category: part name}


def watts(build):
    cpu = CPU.get(build.get("cpu"), (None, 0, 0))[2]
    gpu = GPU.get(build.get("gpu"), (0,))[0]
    return cpu + gpu + 90  # board, memory, drives and fans


def recommended_psu(build):
    return int(watts(build) * 1.3)


def problems(build):
    """Return (errors, warnings) for the chosen parts."""
    errors, warnings = [], []
    cpu, board = CPU.get(build.get("cpu")), BOARD.get(build.get("board"))
    ram, gpu = RAM.get(build.get("ram")), GPU.get(build.get("gpu"))
    psu, cooler = PSU.get(build.get("psu")), COOLER.get(build.get("cooler"))
    case = CASE.get(build.get("case"))
    if cpu and board and cpu[0] != board[0]:
        errors.append(f"CPU Socket {cpu[0]} Does Not Fit The {board[0]} Board")
    if ram and board and ram[0] != board[1]:
        errors.append(f"The Board Needs {board[1]} Memory, Not {ram[0]}")
    if cpu and ram and cpu[0] == "AM4" and ram[0] != "DDR4":
        errors.append("AM4 Processors Only Support DDR4")
    if cpu and ram and cpu[0] in ("AM5", "LGA1851") and ram[0] != "DDR5":
        errors.append(f"{cpu[0]} Processors Only Support DDR5")
    if cpu and gpu and gpu[0] == 0 and not cpu[3]:
        errors.append("This CPU Has No Integrated Graphics; Add A Graphics Card")
    if cpu and cooler:
        if cpu[0] not in cooler[1]:
            errors.append("The Cooler Does Not Support This Socket")
        if cooler[0] < cpu[2]:
            warnings.append("The Cooler Is Weak For This CPU Under Full Load")
    if board and case and board[2] not in case[0]:
        errors.append(f"The {board[2]} Board Does Not Fit This Case")
    if psu:
        if psu < watts(build):
            errors.append(f"The Power Supply Is Below The Estimated Draw ({watts(build)}W)")
        elif psu < recommended_psu(build):
            warnings.append(f"Recommended Power Supply Is At Least {recommended_psu(build)}W")
    if cpu and board and cpu[4] == 3 and board[3] == 1:
        warnings.append("This Board Has Weak Power Delivery For This CPU")
    if cpu and gpu and gpu[2] == 3 and cpu[4] == 1:
        warnings.append("The CPU May Bottleneck This Graphics Card")
    if cpu and board and cpu[0] in ("AM4", "LGA1700", "AM5"):
        warnings.append("Make Sure The Board BIOS Is New Enough For This CPU")
    return errors, warnings


def summary(build):
    lines = [f"{TITLES[c]}: `{build.get(c, '-')}`" for c in ORDER]
    lines += ["", f"**֍ Estimated Draw:** `{watts(build)}W` · Recommended PSU: `{recommended_psu(build)}W+`"]
    errors, warnings = problems(build)
    lines += [f"❌ {e}" for e in errors] + [f"⚠️ {w}" for w in warnings]
    if not errors and len(build) == len(ORDER):
        lines.append("✅ The Parts Are Compatible. Confirm GPU Length And Cooler Height For Your Case.")
    return "\n".join(lines)


def compatible(build, category, name):
    trial = dict(build)
    trial[category] = name
    return not problems(trial)[0]


def options(build, category):
    return [n for n in CATALOG[category] if compatible(build, category, n)]


def key(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def find(query, category=None):
    wanted = key(query)
    if not wanted:
        return None
    pool = [(c, n) for c in ([category] if category else ORDER) for n in CATALOG[c]]
    for match in (lambda n: key(n) == wanted, lambda n: key(n).endswith(wanted), lambda n: wanted in key(n)):
        hits = [item for item in pool if match(item[1])]
        if hits:
            return min(hits, key=lambda item: len(item[1]))
    return None


def describe(category, name):
    data = CATALOG[category][name]
    lines = [f"**{TITLES[category]} — {name}**", ""]
    if category == "cpu":
        lines += [f"Socket: `{data[0]}`", f"Base Power: `{data[1]}W` · Peak: `{data[2]}W`",
                  f"Integrated Graphics: `{'Yes' if data[3] else 'No'}`"]
    elif category == "board":
        lines += [f"Socket: `{data[0]}`", f"Memory: `{data[1]}`", f"Size: `{data[2]}`", data[4]]
    elif category == "ram":
        lines += [f"Type: `{data[0]}`", f"Capacity: `{data[1]}GB`"]
    elif category == "gpu":
        lines += [f"Board Power: `{data[0]}W`", f"VRAM: `{data[1]}GB`"]
    elif category == "ssd":
        lines += [f"Interface: `{data[0]}`", f"Capacity: `{data[1]}GB`"]
    elif category == "psu":
        lines += [f"Output: `{data}W`"]
    elif category == "cooler":
        lines += [f"Cooling Capacity: About `{data[0]}W`", f"Sockets: `{', '.join(data[1])}`"]
    else:
        lines += [f"Board Sizes: `{', '.join(data[0])}`"]
    lines += ["", LEARN[category]]
    return "\n".join(lines)


@client.Command(command="PCAuto (game|render|office|stream)(?: (low|mid|high))?")
async def pcauto(event):
    use = event.pattern_match.group(1).lower()
    level = (event.pattern_match.group(2) or "mid").lower()
    build = dict(zip(("cpu", "board", "gpu", "ram", "ssd", "psu", "cooler", "case"),
                     AUTO[use][("low", "mid", "high").index(level)]))
    await event.edit(f"**֍ {use.title()} Build ( {level} )**\n\n{summary(build)}")


@client.Command(command="PCParts (cpu|board|ram|gpu|ssd|psu|cooler|case)")
async def pcparts(event):
    category = event.pattern_match.group(1).lower()
    lines = [f"**{TITLES[category]}**", ""] + [f"• `{n}`" for n in CATALOG[category]]
    await event.edit("\n".join(lines))


@client.Command(command="PCPart (.+)")
async def pcpart(event):
    found = find(event.pattern_match.group(1))
    if not found:
        return await event.edit(client.getstrings(STRINGS)["notfound"].format(f"{client.CMD}PCParts"))
    await event.edit(describe(*found))


@client.Command(command="PCMatch (.+)")
async def pcmatch(event):
    found = find(event.pattern_match.group(1))
    if not found:
        return await event.edit(client.getstrings(STRINGS)["notfound"].format(f"{client.CMD}PCParts"))
    category, name = found
    related = {"cpu": ("board", "ram", "cooler"), "board": ("cpu", "ram", "case"), "ram": ("board", "cpu"),
               "gpu": ("psu", "cpu"), "ssd": ("board",), "psu": ("gpu",), "cooler": ("cpu",), "case": ("board",)}
    lines = [f"**֍ Compatible With {name}**"]
    for other in related[category]:
        lines += ["", f"**{TITLES[other]}**"] + [f"• `{n}`" for n in options({category: name}, other)]
    await event.edit("\n".join(lines)[:4000])


@client.Command(command="PCCheck (.+)")
async def pccheck(event):
    build, unknown = {}, []
    for text in event.pattern_match.group(1).split("+"):
        found = find(text)
        if found:
            build[found[0]] = found[1]
        else:
            unknown.append(text.strip())
    reply = f"**֍ Compatibility Check**\n\n{summary(build)}"
    if unknown:
        reply += "\n\n**֍ Unknown:** " + ", ".join(f"`{u}`" for u in unknown)
    await event.edit(reply)


@client.Command(command="PCPrice (.+)")
async def pcprice(event):
    query = event.pattern_match.group(1).strip()
    await event.edit(client.STRINGS["wait"])
    try:
        response = await httpclient.acached_get(
            "https://api.torob.com/v4/base-product/search/", ttl=300, params={"q": query, "page": 0, "size": 12})
        response.raise_for_status()
        items = [i for i in response.json().get("results", []) if i.get("price")]
    except Exception as exc:
        return await event.edit(client.getstrings(STRINGS)["failed"].format(str(exc).replace("`", "'")[:150]))
    if not items:
        return await event.edit(client.getstrings(STRINGS)["notfound"].format(f"{client.CMD}PCPrice <Name>"))
    lines = [f"**֍ Torob:** `{query}`", ""]
    for item in items[:12]:
        name = str(item.get("name1", "")).replace("[", "(").replace("]", ")").replace("*", "")
        url = "https://torob.com" + item.get("web_client_absolute_url", "")
        lines.append(f"• [{name}]({url}) — `{item.get('price_text', '')}`")
    await event.edit("\n".join(lines)[:4000], link_preview=False)


@client.Command(command="PCLearn (cpu|board|ram|gpu|ssd|psu|cooler|case|assemble)")
async def pclearn(event):
    await event.edit(LEARN[event.pattern_match.group(1).lower()])


# ------------------------------------------------------------------ step by step builder
def step_view(bid):
    build = SESSIONS[bid]
    missing = [c for c in ORDER if c not in build]
    text = "**֍ PC Builder**\n\n" + summary(build)
    rows = []
    if missing:
        category = missing[0]
        text += f"\n\n**Choose: {TITLES[category]}**"
        names = list(CATALOG[category])
        buttons = [Button.inline(n, data=f"PCB:{bid}:set:{ORDER.index(category)}:{names.index(n)}")
                   for n in options(build, category)]
        rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    nav = []
    if build:
        nav.append(Button.inline("↩️ Back", data=f"PCB:{bid}:back:0:0"))
        nav.append(Button.inline("🔄 Reset", data=f"PCB:{bid}:reset:0:0"))
    if nav:
        rows.append(nav)
    rows.append([Button.inline(client.STRINGS["inline"]["Close"], data=f"PCB:{bid}:close:0:0")])
    return text, rows


@client.Command(command="PCBuild")
async def pcbuild(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "PCBuild")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="^PCBuild$")
async def pcbuildinline(event):
    bid = secrets.token_hex(4)
    SESSIONS[bid] = {}
    while len(SESSIONS) > 200:
        SESSIONS.pop(next(iter(SESSIONS)))
    text, rows = step_view(bid)
    await event.answer([event.builder.article("TNTSelf - PC Builder", text=text, buttons=rows)], cache_time=0)


@client.Callback(data=r"^PCB:([0-9a-f]+):(set|back|reset|close):(\d+):(\d+)$")
async def pcbuildcallback(event):
    bid, action, cat, index = (g.decode() if isinstance(g, bytes) else g for g in event.data_match.groups())
    if action == "close":
        SESSIONS.pop(bid, None)
        return await event.edit("**֍ The PC Builder Is Closed.**")
    if bid not in SESSIONS:
        return await event.answer("This Builder Expired. Send The Command Again.", alert=True)
    build = SESSIONS[bid]
    if action == "set":
        category = ORDER[int(cat)]
        build[category] = list(CATALOG[category])[int(index)]
    elif action == "back" and build:
        build.pop(next(reversed(build)))
    elif action == "reset":
        build.clear()
    text, rows = step_view(bid)
    await event.edit(text=text, buttons=rows)
