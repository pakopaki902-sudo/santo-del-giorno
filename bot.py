
import os
import re
import requests
import discord

from bs4 import BeautifulSoup
from datetime import datetime
from zoneinfo import ZoneInfo

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])
FORCE_SEND = os.getenv("FORCE_SEND", "false") == "true"

# Data italiana
oggi = datetime.now(ZoneInfo("Europe/Rome"))

if oggi.hour != 8 and not FORCE_SEND:
    print("Non sono ancora le 08:00.")
    raise SystemExit(0)

# URL specifico per la data odierna
data = oggi.strftime("%Y%m%d")
URL = f"https://www.chiesacattolica.it/santo-del-giorno/?data-liturgia={data}"

response = requests.get(
    URL,
    headers={"User-Agent": "Mozilla/5.0"},
    timeout=30
)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

# Trova il titolo del santo
h1 = soup.find("h1")

if not h1:
    raise Exception("Titolo del santo non trovato.")

titolo = h1.get_text(" ", strip=True)

# Cerca la sezione Dal Martirologio
descrizione = None

for heading in soup.find_all(["h2", "h3", "h4"]):
    testo = " ".join(heading.get_text(" ", strip=True).split())

    if "dal martirologio" in testo.lower():
        paragrafo = heading.find_next("p")

        if paragrafo:
            descrizione = paragrafo.get_text(" ", strip=True)
            break

if not descrizione:
    raise Exception(
        "Descrizione non trovata. "
        f"Titolo trovato: {titolo}. "
        f"URL: {URL}"
    )

print("SANTO:", titolo)
print("DESCRIZIONE:", descrizione)

# Crea il collegamento Discord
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
            url=URL
        )

        embed.add_field(
            name="📅 Data",
            value=oggi.strftime("%d/%m/%Y"),
            inline=True
        )

        embed.set_footer(
            text="Fonte: Chiesa Cattolica - CEI"
        )

        await canale.send(embed=embed)

        print("MESSAGGIO INVIATO CORRETTAMENTE!")

    except Exception as errore:
        print("ERRORE DISCORD:", errore)
        raise

    finally:
        await client.close()

client.run(TOKEN)
