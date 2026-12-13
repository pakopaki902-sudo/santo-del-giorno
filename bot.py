
import os
import discord
import requests

from bs4 import BeautifulSoup
from datetime import datetime
from zoneinfo import ZoneInfo

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])
FORCE_SEND = os.getenv("FORCE_SEND", "false") == "true"

oggi = datetime.now(ZoneInfo("Europe/Rome"))

if oggi.hour != 8 and not FORCE_SEND:
    print("Non sono ancora le 08:00.")
    raise SystemExit(0)

URL = "https://www.chiesacattolica.it/santo-del-giorno/"

response = requests.get(
    URL,
    headers={"User-Agent": "Mozilla/5.0"},
    timeout=30
)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

# Trova il titolo principale
titolo_elemento = soup.find("h1")

if not titolo_elemento:
    raise Exception("Titolo del santo non trovato.")

titolo = titolo_elemento.get_text(" ", strip=True)

# Trova la descrizione del Martirologio
descrizione = None

for intestazione in soup.find_all(["h2", "h3"]):
    if "Dal Martirologio" in intestazione.get_text(" ", strip=True):
        paragrafo = intestazione.find_next("p")
        if paragrafo:
            descrizione = paragrafo.get_text(" ", strip=True)
            break

if not descrizione:
    raise Exception("Descrizione del santo non trovata.")

print("Santo trovato:", titolo)
print("Descrizione:", descrizione)

# Collegamento Discord
intents = discord.Intents.none()
client = discord.Client(intents=intents)

@client.event
async def on_ready():
    try:
        canale = await client.fetch_channel(CHANNEL_ID)

        embed = discord.Embed(
            title="🙏 Santo del giorno",
            description=f"**{titolo}**\n\n{descrizione}",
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
        print("MESSAGGIO INVIATO!")

    finally:
        await client.close()

client.run(TOKEN)
