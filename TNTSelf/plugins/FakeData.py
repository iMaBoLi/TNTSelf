import random
import string

from TNTSelf import client

__NAME__ = "Fake Data"
__INFO__ = {
    "Help": "To Get Fake Addresses And Fake Cards For Testing Websites!",
    "Commands": {
        "{CMD}gfakeaddress": {
            "Help": "To Get A Fake Address To Use In Websites"
        },
        "{CMD}gfakeaddress <Count>": {
            "Help": "To Get Several Fake Addresses",
            "Input": {
                "<Count>": "Number Of Addresses ( 1 To 10 )"
            }
        },
        "{CMD}gfakecard": {
            "Help": "To Get A Fake Card To Use In Websites"
        },
        "{CMD}gfakecard <Count>": {
            "Help": "To Get Several Fake Cards",
            "Input": {
                "<Count>": "Number Of Cards ( 1 To 10 )"
            },
            "Note": "The Card Numbers Pass The Luhn Check But Are Not Real Cards And Cannot Be Used For Payments."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "address": "**{STR} Fake Address** ( `{}` )\n\n**{STR} Name:** `{}`\n**{STR} Street:** `{}`\n**{STR} City:** `{}`\n**{STR} State:** `{}`\n**{STR} Zip:** `{}`\n**{STR} Country:** `United States`\n**{STR} Phone:** `{}`",
    "card": "**{STR} Fake Card** ( `{}` )\n\n**{STR} Brand:** `{}`\n**{STR} Number:** `{}`\n**{STR} Expiry:** `{}`\n**{STR} CVV:** `{}`\n**{STR} Holder:** `{}`",
    "badcount": "**{STR} The Count Must Be Between 1 And 10!**",
}

FIRST = ["James", "Mary", "John", "Linda", "Robert", "Emma", "Michael", "Olivia", "William", "Sophia", "David", "Grace",
         "Daniel", "Chloe", "Henry", "Ella", "Lucas", "Mia", "Ethan", "Ava"]
LAST = ["Smith", "Johnson", "Brown", "Taylor", "Miller", "Wilson", "Moore", "Clark", "Lewis", "Walker", "Hall", "Young",
        "King", "Wright", "Scott", "Green", "Baker", "Adams", "Nelson", "Carter"]
STREETS = ["Main St", "Oak Ave", "Maple Dr", "Cedar Ln", "Pine St", "Elm St", "Lake View Rd", "Sunset Blvd", "Park Ave",
           "Washington St", "Hillcrest Rd", "River Rd"]
PLACES = [("New York", "NY", "100"), ("Los Angeles", "CA", "900"), ("Chicago", "IL", "606"), ("Houston", "TX", "770"),
          ("Phoenix", "AZ", "850"), ("Seattle", "WA", "981"), ("Denver", "CO", "802"), ("Miami", "FL", "331"),
          ("Boston", "MA", "021"), ("Atlanta", "GA", "303"), ("Portland", "OR", "972"), ("Austin", "TX", "787")]
BRANDS = [("Visa", ["4"], 16, 3), ("Mastercard", ["51", "52", "53", "54", "55"], 16, 3), ("Amex", ["34", "37"], 15, 4),
          ("Discover", ["6011", "65"], 16, 3)]


def luhn_digit(partial):
    total = 0
    for index, char in enumerate(reversed(partial)):
        digit = int(char)
        if index % 2 == 0:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return str((10 - total % 10) % 10)


def fake_name():
    return f"{random.choice(FIRST)} {random.choice(LAST)}"


def fake_address():
    city, state, prefix = random.choice(PLACES)
    street = f"{random.randint(10, 9999)} {random.choice(STREETS)}"
    zipcode = prefix + "".join(random.choices(string.digits, k=2))
    phone = f"+1 ({random.randint(201, 989)}) {random.randint(200, 999)}-{random.randint(1000, 9999)}"
    return fake_name(), street, city, state, zipcode, phone


def fake_card():
    brand, prefixes, length, cvv_len = random.choice(BRANDS)
    body = random.choice(prefixes)
    body += "".join(random.choices(string.digits, k=length - len(body) - 1))
    number = body + luhn_digit(body)
    if length == 15:
        number = f"{number[:4]} {number[4:10]} {number[10:]}"
    else:
        number = " ".join(number[i:i + 4] for i in range(0, 16, 4))
    expiry = f"{random.randint(1, 12):02d}/{random.randint(28, 33)}"
    cvv = "".join(random.choices(string.digits, k=cvv_len))
    return brand, number, expiry, cvv, fake_name().upper()


def parse_count(event):
    value = event.pattern_match.group(1)
    count = int(value) if value else 1
    return count if 1 <= count <= 10 else None


@client.Command(command=r"gfakeaddress ?(\d*)")
async def gfakeaddress(event):
    await event.edit(client.STRINGS["wait"])
    strings = client.getstrings(STRINGS)
    count = parse_count(event)
    if not count:
        return await event.edit(strings["badcount"])
    blocks = [strings["address"].format(i, *fake_address()) for i in range(1, count + 1)]
    await event.edit("\n\n".join(blocks))


@client.Command(command=r"gfakecard ?(\d*)")
async def gfakecard(event):
    await event.edit(client.STRINGS["wait"])
    strings = client.getstrings(STRINGS)
    count = parse_count(event)
    if not count:
        return await event.edit(strings["badcount"])
    blocks = [strings["card"].format(i, *fake_card()) for i in range(1, count + 1)]
    await event.edit("\n\n".join(blocks))
