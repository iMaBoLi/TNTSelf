import asyncio
import re
import socket
import ssl
from datetime import datetime, timezone

import requests
from TNTSelf.functions import httpclient

from TNTSelf import client
from TNTSelf.functions.strings import hbold

__NAME__ = "Net Tools"
__INFO__ = {
    "Help": "To Look Up An IP Or Domain, Read DNS Records, Check An SSL Certificate And Test If A Port Is Open!",
    "Commands": {
        "{CMD}IpInfo [IP/Domain]": {
            "Help": "To Get Country, City, Provider And Time Zone Of An IP Or Domain ( Without Input, Your Server IP )",
            "Input": {"[IP/Domain]": "An IP Address Or A Domain"}
        },
        "{CMD}Dns <Domain> [Type]": {
            "Help": "To Read DNS Records Of A Domain",
            "Input": {"<Domain>": "Domain Like example.com", "[Type]": "A, AAAA, MX, TXT, NS, CNAME, SOA ( Default A )"}
        },
        "{CMD}SslInfo <Domain>": {
            "Help": "To See Issuer And Expiry Date Of The SSL Certificate Of A Domain",
            "Input": {"<Domain>": "Domain Like example.com"}
        },
        "{CMD}Port <Host> <Port>": {
            "Help": "To Check If A TCP Port Of A Host Is Open",
            "Input": {"<Host>": "Domain Or IP", "<Port>": "Port Number 1-65535"}
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

HEADERS = {"User-Agent": "TNTSelf/1.15"}
DNS_TYPES = {"A": 1, "NS": 2, "CNAME": 5, "SOA": 6, "MX": 15, "TXT": 16, "AAAA": 28}
HOST = re.compile(r"^(?:https?://)?([A-Za-z0-9.\-:\[\]]+?)(?:[/?#].*)?$")


def clean_host(raw):
    match = HOST.match(raw.strip())
    return match.group(1).strip("[]") if match else None


def fetch_ip(target):
    response = httpclient.get(f"https://ipwho.is/{target}", headers=HEADERS, timeout=(8, 15))
    data = response.json()
    if not data.get("success"):
        raise ValueError(data.get("message", "Lookup Failed"))
    return data


def fetch_dns(name, kind):
    response = httpclient.get("https://cloudflare-dns.com/dns-query", params={"name": name, "type": kind},
                            headers={"accept": "application/dns-json", **HEADERS}, timeout=(8, 15))
    response.raise_for_status()
    return response.json()


def fetch_ssl(host):
    context = ssl.create_default_context()
    with socket.create_connection((host, 443), timeout=10) as sock:
        with context.wrap_socket(sock, server_hostname=host) as tls:
            cert = tls.getpeercert()
            version = tls.version()
    return cert, version


def check_port(host, port):
    start = datetime.now()
    with socket.create_connection((host, port), timeout=6):
        pass
    return int((datetime.now() - start).total_seconds() * 1000)


@client.Command(command=r"IpInfo(?: (\S+))?", limitCmd=20)
async def ipinfo(event):
    raw = event.pattern_match.group(1)
    target = clean_host(raw) if raw else ""
    if raw and not target:
        return await event.edit(hbold("❌ Invalid IP Or Domain."), parse_mode="html")
    await event.edit(client.STRINGS["wait"])
    try:
        if target and not re.match(r"^[\d.:a-fA-F]+$", target):
            target = await asyncio.to_thread(socket.gethostbyname, target)
        data = await asyncio.to_thread(fetch_ip, target)
        conn = data.get("connection") or {}
        zone = data.get("timezone") or {}
        lines = [f"🌐 IP INFO · {data['ip']}", "",
                 f"🏳️ Country: {data.get('country', '?')} ( {data.get('country_code', '?')} ) {data.get('flag', {}).get('emoji', '')}",
                 f"🏙 Region / City: {data.get('region', '?')} / {data.get('city', '?')}",
                 f"📍 Location: {data.get('latitude')}, {data.get('longitude')}",
                 f"🏢 Provider: {conn.get('isp') or conn.get('org') or '?'}",
                 f"🔢 ASN: {conn.get('asn', '?')}",
                 f"🕒 Time Zone: {zone.get('id', '?')} ( UTC{zone.get('utc', '')} )",
                 f"📮 Type: {data.get('type', '?')}"]
        await event.edit(hbold("\n".join(lines)), parse_mode="html")
    except Exception as exc:
        await event.edit(hbold("❌ Lookup Failed: " + str(exc)[:150]), parse_mode="html")


@client.Command(command=r"Dns (\S+)(?: (\S+))?", limitCmd=20)
async def dns(event):
    name = clean_host(event.pattern_match.group(1))
    kind = (event.pattern_match.group(2) or "A").upper()
    if not name or kind not in DNS_TYPES:
        return await event.edit(hbold("❌ Use: Dns example.com [" + "/".join(DNS_TYPES) + "]"), parse_mode="html")
    await event.edit(client.STRINGS["wait"])
    try:
        data = await asyncio.to_thread(fetch_dns, name, kind)
        if data.get("Status") == 3:
            return await event.edit(hbold(f"❌ The Domain {name} Does Not Exist."), parse_mode="html")
        answers = [a for a in data.get("Answer", []) if a.get("type") == DNS_TYPES[kind]] or data.get("Answer", [])
        if not answers:
            return await event.edit(hbold(f"📭 No {kind} Records For {name}."), parse_mode="html")
        lines = [f"🧭 DNS · {name} · {kind}", ""]
        for item in answers[:20]:
            lines.append(f"• {item.get('data')}  ( TTL {item.get('TTL')} )")
        await event.edit(hbold("\n".join(lines)[:4000]), parse_mode="html")
    except Exception as exc:
        await event.edit(hbold("❌ DNS Lookup Failed: " + str(exc)[:150]), parse_mode="html")


@client.Command(command=r"SslInfo (\S+)", limitCmd=20)
async def sslinfo(event):
    host = clean_host(event.pattern_match.group(1))
    if not host:
        return await event.edit(hbold("❌ Invalid Domain."), parse_mode="html")
    await event.edit(client.STRINGS["wait"])
    try:
        cert, version = await asyncio.to_thread(fetch_ssl, host)
        flat = lambda items: {k: v for part in items for k, v in part}
        issuer = flat(cert.get("issuer", ()))
        subject = flat(cert.get("subject", ()))
        end = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        begin = datetime.strptime(cert["notBefore"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        left = (end - datetime.now(timezone.utc)).days
        names = [v for k, v in cert.get("subjectAltName", ()) if k == "DNS"][:6]
        lines = [f"🔒 SSL · {host}", "",
                 f"📛 Subject: {subject.get('commonName', '?')}",
                 f"🏛 Issuer: {issuer.get('organizationName', '?')} ( {issuer.get('commonName', '?')} )",
                 f"📅 Valid From: {begin:%Y-%m-%d}", f"⏳ Expires: {end:%Y-%m-%d} ( {left} Days Left )",
                 f"🔐 Protocol: {version}", f"🌍 Names: {', '.join(names)}"]
        await event.edit(hbold("\n".join(lines)), parse_mode="html")
    except Exception as exc:
        await event.edit(hbold("❌ Could Not Read The Certificate: " + str(exc)[:150]), parse_mode="html")


@client.Command(command=r"Port (\S+) (\d{1,5})", limitCmd=20)
async def port(event):
    host = clean_host(event.pattern_match.group(1))
    number = int(event.pattern_match.group(2))
    if not host or not 1 <= number <= 65535:
        return await event.edit(hbold("❌ Use: Port example.com 443"), parse_mode="html")
    await event.edit(client.STRINGS["wait"])
    try:
        ms = await asyncio.to_thread(check_port, host, number)
        await event.edit(hbold(f"🟢 {host}:{number} Is Open ( {ms} ms )"), parse_mode="html")
    except Exception as exc:
        await event.edit(hbold(f"🔴 {host}:{number} Is Closed Or Unreachable ( {str(exc)[:80]} )"), parse_mode="html")
