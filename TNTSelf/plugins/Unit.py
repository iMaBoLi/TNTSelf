import re

from TNTSelf import client
from TNTSelf.functions.strings import hbold

__NAME__ = "Unit"
__INFO__ = {
    "Help": "To Convert Length, Weight, Volume, Area, Speed, Data Size, Time And Temperature Units!",
    "Commands": {
        "{CMD}Unit <Num> <From> <To>": {
            "Help": "To Convert A Number From One Unit To Another",
            "Input": {"<Num>": "Number", "<From>": "Source Unit Like km, Lb, C", "<To>": "Target Unit Like Mi, kg, F"},
            "Note": "Example: `Unit 10 km mi`. Use `Unit 10 km` To See The Number In Every Unit Of That Kind."
        },
        "{CMD}Units": {
            "Help": "To See All Supported Units"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

# every unit is stored as a factor to the base unit of its group
GROUPS = {
    "Length ( m )": {"mm": 0.001, "cm": 0.01, "m": 1, "km": 1000, "in": 0.0254, "ft": 0.3048, "yd": 0.9144,
                     "mi": 1609.344, "nmi": 1852},
    "Weight ( g )": {"mg": 0.001, "g": 1, "kg": 1000, "t": 1e6, "oz": 28.349523125, "lb": 453.59237, "st": 6350.29318},
    "Volume ( l )": {"ml": 0.001, "l": 1, "m3": 1000, "tsp": 0.00492892, "tbsp": 0.0147868, "cup": 0.236588,
                     "floz": 0.0295735, "pt": 0.473176, "gal": 3.78541},
    "Area ( m2 )": {"mm2": 1e-6, "cm2": 1e-4, "m2": 1, "ha": 10000, "km2": 1e6, "in2": 0.00064516, "ft2": 0.09290304,
                    "ac": 4046.8564224, "mi2": 2589988.110336},
    "Speed ( m/s )": {"ms": 1, "kmh": 1 / 3.6, "mph": 0.44704, "kn": 0.514444, "fps": 0.3048, "mach": 340.29},
    "Data ( B )": {"b": 0.125, "B": 1, "KB": 1024, "MB": 1024 ** 2, "GB": 1024 ** 3, "TB": 1024 ** 4, "PB": 1024 ** 5},
    "Time ( s )": {"ms_": 0.001, "s": 1, "min": 60, "h": 3600, "d": 86400, "w": 604800, "mo": 2629746, "y": 31556952},
}
TEMPS = ("c", "f", "k")
ALIASES = {"meter": "m", "metre": "m", "meters": "m", "kilometer": "km", "kilometers": "km", "mile": "mi", "miles": "mi",
           "foot": "ft", "feet": "ft", "inch": "in", "inches": "in", "yard": "yd", "gram": "g", "grams": "g",
           "kilogram": "kg", "pound": "lb", "pounds": "lb", "lbs": "lb", "ounce": "oz", "liter": "l", "litre": "l",
           "gallon": "gal", "kph": "kmh", "km/h": "kmh", "m/s": "ms", "knot": "kn", "sec": "s", "second": "s",
           "seconds": "s", "minute": "min", "minutes": "min", "hour": "h", "hours": "h", "day": "d", "days": "d",
           "week": "w", "month": "mo", "year": "y", "celsius": "c", "fahrenheit": "f", "kelvin": "k", "°c": "c",
           "°f": "f", "tonne": "t", "msec": "ms_", "bit": "b", "byte": "B", "kb": "KB", "mb": "MB", "gb": "GB",
           "tb": "TB", "pb": "PB"}
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٫٬", "01234567890123456789.,")


def normal(name):
    name = name.strip()
    if name in ("B", "b", "KB", "MB", "GB", "TB", "PB"):
        return name
    low = name.lower()
    low = ALIASES.get(low, low)
    return ALIASES.get(low, low)


def find(unit):
    unit = normal(unit)
    if unit in TEMPS:
        return "Temperature", unit
    for group, table in GROUPS.items():
        if unit in table:
            return group, unit
    return None, unit


def temp_to_c(value, unit):
    return value if unit == "c" else (value - 32) * 5 / 9 if unit == "f" else value - 273.15


def temp_from_c(value, unit):
    return value if unit == "c" else value * 9 / 5 + 32 if unit == "f" else value + 273.15


def convert(value, source, target):
    group, source = find(source)
    group2, target = find(target)
    if not group or group != group2:
        return None
    if group == "Temperature":
        return temp_from_c(temp_to_c(value, source), target)
    table = GROUPS[group]
    return value * table[source] / table[target]


def fmt(number):
    if number == 0:
        return "0"
    if abs(number) >= 1e12 or abs(number) < 1e-6:
        return f"{number:.6e}"
    text = f"{number:,.8f}".rstrip("0").rstrip(".")
    return text


def label(unit):
    return unit.rstrip("_") if unit != "ms_" else "msec"


@client.Command(command=r"Unit ([\-+]?[\d.,۰-۹٠-٩٫٬]+) (\S+)(?: (?:to |in )?(\S+))?")
async def unit(event):
    raw, source, target = event.pattern_match.groups()
    try:
        value = float(raw.translate(DIGITS).replace(",", ""))
    except ValueError:
        return await event.edit(hbold("❌ The Number Is Not Valid."), parse_mode="html")
    group, source_n = find(source)
    if not group:
        return await event.edit(hbold(f"❌ Unknown Unit {source}. See Units."), parse_mode="html")
    if not target:
        if group == "Temperature":
            names = [u for u in TEMPS if u != source_n]
        else:
            names = [u for u in GROUPS[group] if u != source_n]
        lines = [f"⚖️ {fmt(value)} {label(source_n)}  ( {group} )", ""]
        lines += [f"• {fmt(convert(value, source_n, u))} {label(u)}" for u in names]
        return await event.edit("\n".join(lines)[:4000], parse_mode="")
    result = convert(value, source, target)
    if result is None:
        return await event.edit(hbold(f"❌ Cannot Convert {source} To {target}. They Are Different Kinds Of Units."), parse_mode="html")
    await event.edit(f"⚖️ {fmt(value)} {label(source_n)} = {fmt(result)} {label(normal(target))}", parse_mode="")


@client.Command(command=r"Units")
async def units(event):
    lines = ["⚖️ UNITS", ""]
    lines.append("Temperature: C, F, K")
    for group, table in GROUPS.items():
        lines.append(f"{group}: " + ", ".join(label(u) for u in table))
    lines += ["", "Example: Unit 10 km Mi"]
    await event.edit(hbold("\n".join(lines)[:4000]), parse_mode="html")
