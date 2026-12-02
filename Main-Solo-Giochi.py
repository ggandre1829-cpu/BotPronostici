
import discord
from discord.ext import commands, tasks
import json, os, random, datetime, asyncio

TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.reactions = True

bot = commands.Bot(command_prefix="!", intents=intents)

GIOCHI = [
    ("Quale è la capitale d'Italia?", ["Milano", "Roma", "Napoli"], 1),
    ("Quanto fa 7 x 8?", ["54", "56", "64"], 1),
    ("Chi ha vinto i Mondiali 2022?", ["Francia", "Argentina", "Brasile"], 1),
    ("Quale pianeta è detto Pianeta Rosso?", ["Venere", "Marte", "Giove"], 1),
    ("Quale è il fiume più lungo del mondo?", ["Nilo", "Amazzoni", "Po"], 0),
    ("In che anno è nato il calcio moderno? (scherzo) Quale colore si ottiene con blu + giallo?", ["Verde", "Viola", "Arancione"], 0),
    ("Quanti giocatori ha una squadra di calcio in campo?", ["10", "11", "12"], 1),
    ("Quale è la capitale della Francia?", ["Lione", "Parigi", "Marsiglia"], 1),
    ("Quanto fa 100 - 37?", ["63", "73", "67"], 0),
    ("Quale animale è il simbolo della Juventus?", ["Leone", "Zebra", "Toro"], 1),
    ("Quale è lo sport con la palla ovale?", ["Rugby", "Tennis", "Golf"], 0),
    ("Quante sono le lettere dell'alfabeto italiano?", ["21", "26", "22"], 0),
    ("Quale squadra ha la maglia rossonera?", ["Inter", "Milan", "Juventus"], 1),
    ("Quanto fa 15 + 15?", ["25", "30", "35"], 1),
    ("Dove si trova il Colosseo?", ["Milano", "Roma", "Firenze"], 1),
    ("Quale è il mare vicino a Trinitapoli?", ["Adriatico", "Tirreno", "Ionio"], 0),
    ("Quanti minuti dura una partita di calcio?", ["80", "90", "100"], 1),
    ("Quale è il pallone d'oro 2024? (Rodri)", ["Rodri", "Mbappe", "Haaland"], 0),
    ("Quale numero ha Messi al Inter Miami?", ["10", "7", "30"], 0),
    ("In pallavolo, quanti punti per vincere un set? (25)", ["21", "25", "15"], 1),
]

def carica():
    if not os.path.exists("dati.json"):
        return {"punti": {}, "canale_votazioni": None, "canale_classifica": None, "messaggio_classifica_id": None, "gioco_attivo": None}
    with open("dati.json") as f:
        d = json.load(f)
    for k,v in {"punti": {}, "canale_votazioni": None, "canale_classifica": None, "messaggio_classifica_id": None, "gioco_attivo": None}.items():
        if k not in d: d[k]=v
    return d

def salva(d):
    with open("dati.json","w") as f:
        json.dump(d,f,indent=4)

def settimana_corrente():
    oggi = datetime.date.today()
    return f"{oggi.isocalendar()[0]}-W{oggi.isocalendar()[1]:02d}"

def mese_corrente():
    oggi = datetime.date.today()
    return f"{oggi.year}-{oggi.month:02d}"

async def aggiorna_classifica():
    dati = carica()
    if not dati.get("canale_classifica"):
        return
    canale = bot.get_channel(dati["canale_classifica"])
    if not canale: return
    # reset settimanale/mensile se cambiato periodo
    # usiamo campi salvati per periodo
    # Per semplicità, i punti settimanali/mensili sono azzerati quando cambia settimana/mese al momento del gioco
    punti = dati["punti"]
    def top(key):
        return sorted(punti.items(), key=lambda x: x[1].get(key,0), reverse=True)
    def testo(key):
        t=""
        for i,(uid,info) in enumerate(top(key)[:10]):
            if info.get(key,0)>0:
                t+=f"{i+1}. {info['nome']} - {info.get(key,0)} punti\n"
        return t or "Ancora nessuno ha punti."
    embed = discord.Embed(title="🏆 CLASSIFICA GIOCHI", color=0xffd700)
    embed.add_field(name="📅 SETTIMANALE", value=testo("settimanale"), inline=False)
    embed.add_field(name="📆 MENSILE", value=testo("mensile"), inline=False)
    embed.add_field(name="👑 DEFINITIVA - MAI SI AZZERA", value=testo("definitivo"), inline=False)
    if dati.get("messaggio_classifica_id"):
        try:
            msg = await canale.fetch_message(dati["messaggio_classifica_id"])
            await msg.edit(embed=embed)
            return
        except: pass
    msg = await canale.send(embed=embed)
    dati["messaggio_classifica_id"]=msg.id
    salva(dati)

async def manda_gioco():
    dati = carica()
    if not dati.get("canale_votazioni"):
        return
    canale = bot.get_channel(dati["canale_votazioni"])
    if not canale: return
    # azzera settimanale/mensile se periodo cambiato
    oggi_sett = settimana_corrente()
    oggi_mese = mese_corrente()
    if dati.get("ultima_settimana") != oggi_sett:
        for u in dati["punti"].values(): u["settimanale"]=0
        dati["ultima_settimana"]=oggi_sett
    if dati.get("ultimo_mese") != oggi_mese:
        for u in dati["punti"].values(): u["mensile"]=0
        dati["ultimo_mese"]=oggi_mese
    domanda, opzioni, corretta = random.choice(GIOCHI)
    embed = discord.Embed(title="🎮 NUOVO GIOCO!", description=domanda, color=0x00ff00)
    embed.add_field(name="🇦 A", value=opzioni[0], inline=False)
    embed.add_field(name="🇧 B", value=opzioni[1], inline=False)
    embed.add_field(name="🇨 C", value=opzioni[2], inline=False)
    embed.set_footer(text="Hai 10 minuti per rispondere! Reagisci con 🇦 🇧 o 🇨 - +3 punti se indovini!")
    msg = await canale.send(embed=embed)
    for e in ["🇦","🇧","🇨"]:
        await msg.add_reaction(e)
    dati["gioco_attivo"]={"domanda":domanda,"corretta":corretta,"messaggio_id":msg.id,"canale_id":canale.id,"fine": (datetime.datetime.now()+datetime.timedelta(minutes=10)).isoformat()}
    salva(dati)
    await aggiorna_classifica()

async def chiudi_gioco():
    dati = carica()
    g = dati.get("gioco_attivo")
    if not g: return
    fine = datetime.datetime.fromisoformat(g["fine"])
    if datetime.datetime.now() < fine: return
    canale = bot.get_channel(g["canale_id"])
    if not canale:
        dati["gioco_attivo"]=None; salva(dati); return
    try:
        msg = await canale.fetch_message(g["messaggio_id"])
    except:
        dati["gioco_attivo"]=None; salva(dati); return
    emoji_corretta = ["🇦","🇧","🇨"][g["corretta"]]
    vincitori=[]
    for reaction in msg.reactions:
        if str(reaction.emoji)==emoji_corretta:
            async for user in reaction.users():
                if not user.bot:
                    vincitori.append(user)
    for user in vincitori:
        uid=str(user.id)
        if uid not in dati["punti"]:
            dati["punti"][uid]={"nome":user.display_name,"settimanale":0,"mensile":0,"definitivo":0}
        dati["punti"][uid]["settimanale"]+=3
        dati["punti"][uid]["mensile"]+=3
        dati["punti"][uid]["definitivo"]+=3
        dati["punti"][uid]["nome"]=user.display_name
    dati["gioco_attivo"]=None
    salva(dati)
    nomi=", ".join([u.display_name for u in vincitori]) if vincitori else "Nessuno ha indovinato"
    await canale.send(f"⏰ TEMPO SCADUTO!\nRisposta giusta: **{emoji_corretta}**\nHanno indovinato: {nomi} (+3 punti)")
    await aggiorna_classifica()

@bot.command()
@commands.has_permissions(administrator=True)
async def set_votazioni(ctx, canale: discord.TextChannel):
    dati=carica(); dati["canale_votazioni"]=canale.id; salva(dati)
    await ctx.send(f"Da ora i giochi vanno SOLO in {canale.mention}")

@bot.command()
@commands.has_permissions(administrator=True)
async def set_classifica(ctx, canale: discord.TextChannel):
    dati=carica(); dati["canale_classifica"]=canale.id; salva(dati)
    await ctx.send(f"Da ora la classifica va SOLO in {canale.mention}")
    await aggiorna_classifica()

@bot.command()
@commands.has_permissions(administrator=True)
async def gioco(ctx):
    await manda_gioco()
    await ctx.send("Gioco mandato!")

@bot.command()
async def classifica(ctx):
    await aggiorna_classifica()
    await ctx.send("Classifica aggiornata!")

@bot.command()
async def stato(ctx):
    dati=carica()
    await ctx.send(f"Votazioni: <#{dati.get('canale_votazioni')}> | Classifica: <#{dati.get('canale_classifica')}> | Gioco attivo: {'SI' if dati.get('gioco_attivo') else 'NO'}")

@tasks.loop(hours=1)
async def loop_giochi():
    await bot.wait_until_ready()
    await chiudi_gioco()
    await manda_gioco()

@tasks.loop(minutes=1)
async def loop_chiusura():
    await bot.wait_until_ready()
    await chiudi_gioco()

@bot.event
async def on_ready():
    print(f"Bot online come {bot.user}")
    if not loop_giochi.is_running(): loop_giochi.start()
    if not loop_chiusura.is_running(): loop_chiusura.start()

# Keep-alive per Replit / UptimeRobot
try:
    from flask import Flask
    app = Flask(__name__)
    @app.route("/")
    def home(): return "Bot online!"
    import threading
    threading.Thread(target=lambda: app.run(host="0.0.0.0", port=8080), daemon=True).start()
except Exception as e:
    print("Flask non attivo:", e)

bot.run(TOKEN)
