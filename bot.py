
import os
import requests
import discord
from datetime import datetime
from zoneinfo import ZoneInfo
from html import unescape

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])
FORCE_SEND = os.getenv("FORCE_SEND", "false") == "true"

# Ora italiana
now = datetime.now(ZoneInfo("Europe/Rome"))

if now.hour != 8 and not FORCE_SEND:
    print("Non sono ancora le 08:00 italiane.")
    raise SystemExit(0)

# Recupera i dati dal sito
url = "https://www.santodelgiorno.it/santi.json"
response = requests.get(
    url,
    params={"data": now.strftime("%Y-%m-%d")},
    headers={"User-Agent": "SantoDelGiornoDiscordBot/1.0"},
    timeout=30
)
response.raise_for_status()
data = response.json()

# Cerca i dati del santo anche se il sito
# restituisce i risultati dentro una struttura annidata.
def trova_santi(obj):
    risultati = []

    if isinstance(obj, list):
        for elemento in obj:
            risultati.extend(trova_santi(elemento))

    elif isinstance(obj, dict):
        nome = (
            obj.get("nome")
            or obj.get("name")
            or obj.get("santo")
        )

        if nome:
            risultati.append(obj)
        else:
            for valore in obj.values():
                risultati.extend(trova_santi(valore))

    return risultati


santi = trova_santi(data)

if not santi:
    raise Exception(
        "Non riesco a trovare i santi nei dati ricevuti: "
        + str(data)[:1000]
    )

# Seleziona il primo santo disponibile
santo = santi[0]

nome = unescape(str(
    santo.get("nome")
    or santo.get("name")
    or santo.get("santo")
))

descrizione = unescape(str(
    santo.get("descrizione")
    or santo.get("description")
    or santo.get("agiografia")
    or "Scopri di più sul santo di oggi."
))

tipologia = unescape(str(
    santo.get("tipologia")
    or santo.get("categoria")
    or santo.get("tipo")
    or "Santo del giorno"
))

# Crea il client Discord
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
            value=tipologia[:1000],
            inline=False
        )

        embed.add_field(
            name="Data",
            value=now.strftime("%d/%m/%Y"),
            inline=True
        )

        embed.set_footer(
            text="Fonte: santodelgiorno.it"
        )

        await canale.send(embed=embed)
        print(f"Messaggio inviato correttamente: {nome}")

    except Exception as errore:
        print(f"ERRORE DURANTE L'INVIO: {errore}")
        raise

    finally:
        await client.close()


client.run(TOKEN)
