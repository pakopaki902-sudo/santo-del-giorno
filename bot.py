
import os
import requests
import discord
from datetime import datetime
from zoneinfo import ZoneInfo
from html import unescape

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])

# Controlla l'ora italiana
now = datetime.now(ZoneInfo("Europe/Rome"))

# Alle 08:00 invia il messaggio.
# FORCE_SEND permette di fare una prova manuale.
if now.hour != 8 and os.getenv("FORCE_SEND") != "true":
    print("Non sono ancora le 08:00. Nessun messaggio inviato.")
    raise SystemExit(0)

# Recupera il Santo del giorno
oggi = now.date().isoformat()
url = "https://www.santodelgiorno.it/santi.json"

response = requests.get(
    url,
    params={"data": oggi},
    timeout=20
)
response.raise_for_status()
santi = response.json()

if not santi:
    raise Exception("Nessun santo trovato per oggi!")

# Seleziona il santo principale
santo = next(
    (s for s in santi if s.get("default") == "1"),
    santi[0]
)

nome = unescape(santo["nome"])
tipologia = unescape(santo.get("tipologia", ""))
descrizione = unescape(santo.get("descrizione", ""))

# Crea il messaggio Discord
intents = discord.Intents.none()
client = discord.Client(intents=intents)

@client.event
async def on_ready():
    try:
        canale = await client.fetch_channel(CHANNEL_ID)

        embed = discord.Embed(
            title="🙏 Il Santo del Giorno",
            description=f"**{nome}**\n\n{descrizione[:3500]}",
            color=discord.Color.gold()
        )

        embed.add_field(
            name="Ricorrenza",
            value=tipologia or "Santo del giorno",
            inline=True
        )

        embed.set_footer(
            text=f"Calendario: {oggi} • Fonte: santodelgiorno.it"
        )

        await canale.send(embed=embed)
        print(f"Messaggio inviato: {nome}")

    finally:
        await client.close()

client.run(TOKEN)
