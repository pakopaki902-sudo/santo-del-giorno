
import os
import re
import requests
import discord

from bs4 import BeautifulSoup
from datetime import datetime
from zoneinfo import ZoneInfo
from urllib.parse import urljoin

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])

FORCE_SEND = os.getenv("FORCE_SEND", "false") == "true"

# Data italiana
oggi = datetime.now(ZoneInfo("Europe/Rome"))

if oggi.hour != 8 and not FORCE_SEND:
    print("Non sono ancora le 08:00.")
    raise SystemExit(0)

URL = (
    "https://vaticanstate.va/it/component/content/"
    "category/santo-del-giorno.html?Itemid=312"
)

mesi = [
    "gennaio", "febbraio", "marzo", "aprile",
    "maggio", "giugno", "luglio", "agosto",
    "settembre", "ottobre", "novembre", "dicembre"
]

giorno = oggi.day
mese = mesi[oggi.month - 1]

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 SantoDelGiornoBot/1.0"
})

# Legge l'archivio del Vaticano
response = session.get(URL, timeout=30)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

articolo_url = None
titolo = None

# Cerca l'articolo che corrisponde alla data odierna
for link in soup.find_all("a", href=True):
    testo = " ".join(link.get_text(" ", strip=True).split())

    match = re.match(
        r"(\d{1,2})(?:°|º)?\s+([a-zàèéìòù]+)\s*:",
        testo,
        re.IGNORECASE
    )

    if match:
        giorno_link = int(match.group(1))
        mese_link = match.group(2).lower()

        if giorno_link == giorno and mese_link == mese:
            articolo_url = urljoin(URL, link["href"])
            titolo = testo
            break

if not articolo_url:
    raise Exception(
        f"Non trovo il santo del {giorno} {mese} "
        "nell'archivio del Vaticano."
    )

# Apre l'articolo completo
pagina = session.get(articolo_url, timeout=30)
pagina.raise_for_status()

articolo = BeautifulSoup(pagina.text, "html.parser")

contenitore = (
    articolo.select_one(".com-content-article")
    or articolo.select_one(".item-page")
    or articolo.find("article")
)

if not contenitore:
    raise Exception("Non riesco a trovare il testo dell'articolo.")

h1 = contenitore.find("h1")
if h1:
    titolo = h1.get_text(" ", strip=True)

# Estrae la descrizione
paragrafi = contenitore.find_all("p")

descrizione = "\n\n".join(
    p.get_text(" ", strip=True)
    for p in paragrafi
    if p.get_text(" ", strip=True)
)

if not descrizione:
    raise Exception("Descrizione del santo non trovata.")

# Crea il messaggio Discord
intents = discord.Intents.none()
client = discord.Client(intents=intents)


@client.event
async def on_ready():
    try:
        canale = await client.fetch_channel(CHANNEL_ID)

        embed = discord.Embed(
            title="🙏 Il Santo del Giorno",
            description=f"**{titolo}**\n\n{descrizione[:3500]}",
            color=discord.Color.gold(),
            url=articolo_url
        )

        embed.add_field(
            name="📅 Data",
            value=oggi.strftime("%d/%m/%Y"),
            inline=True
        )

        embed.set_footer(
            text="Fonte ufficiale: Vaticanstate.va"
        )

        await canale.send(embed=embed)

        print("Messaggio inviato correttamente!")

    except Exception as errore:
        print("Errore Discord:", errore)
        raise

    finally:
        await client.close()


client.run(TOKEN)
