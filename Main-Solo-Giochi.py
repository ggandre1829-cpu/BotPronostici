import discord
from discord.ext import commands, tasks
import json, os, datetime, random, asyncio
from dotenv import load_dotenv
load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')
NL = chr(10)
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.reactions = True
bot = commands.Bot(command_prefix='!', intents=intents)
DOMANDE = [
 {'q':'Quanti giocatori ci sono in campo per squadra nel calcio?','A':'10','B':'11','C':'9','ok':'B'},
 {'q':'Quanto dura una partita di calcio (tempi regolamentari)?','A':'80 minuti','B':'100 minuti','C':'90 minuti','ok':'C'},
 {'q':'Quanti set bisogna vincere per vincere una partita di pallavolo?','A':'2','B':'3','C':'5','ok':'B'},
 {'q':'In che anno l\'Italia ha vinto l\'ultimo Mondiale di calcio?','A':'2006','B':'2010','C':'1982','ok':'A'},
 {'q':'Come si chiama il punto nella pallavolo quando batti e fai punto diretto?','A':'Ace','B':'Muro','C':'Bagher','ok':'A'},
 {'q':'Quanti punti servono per vincere un set di pallavolo (senza tie-break)?','A':'21','B':'25','C':'15','ok':'B'},
 {'q':'Quale squadra ha vinto piu Champions League?','A':'Barcellona','B':'Milan','C':'Real Madrid','ok':'C'},
 {'q':'Nel calcio, cosa succede se un giocatore prende 2 cartellini gialli?','A':'Niente','B':'Viene espulso','C':'Fa un rigore','ok':'B'},
 {'q':'Nella pallavolo, chi e il giocatore che difende e ha la maglia diversa?','A':'Il palleggiatore','B':'Il libero','C':'Lo schiacciatore','ok':'B'},
 {'q':'Quanti minuti dura un tempo nel calcio?','A':'45','B':'30','C':'40','ok':'A'},
 {'q':'Dove si sono giocati i Mondiali 2022?','A':'Russia','B':'Qatar','C':'Brasile','ok':'B'},
 {'q':'Nel calcio, da dove si tira il rigore?','A':'Da 9 metri','B':'Da 16 metri','C':'Da 11 metri','ok':'C'},
 {'q':'Quanti tocchi puo fare una squadra nella pallavolo prima di mandare la palla di la?','A':'2','B':'4','C':'3','ok':'C'},
 {'q':'Chi ha vinto il Pallone d\'Oro 2024?','A':'Vinicius','B':'Rodri','C':'Bellingham','ok':'B'},
 {'q':'Nella pallavolo, quanto e alta la rete per gli uomini (circa)?','A':'2,43 metri','B':'2,10 metri','C':'3 metri','ok':'A'},
 {'q':'Quale nazionale ha vinto piu Mondiali di calcio?','A':'Italia','B':'Germania','C':'Brasile','ok':'C'},
 {'q':'Nel calcio, cos\'e il fuorigioco?','A':'Quando sei dietro l\'ultimo difensore','B':'Quando tocchi la palla con la mano','C':'Quando fai fallo','ok':'A'},
 {'q':'Nella pallavolo, il tie-break si gioca a quanti punti?','A':'25','B':'15','C':'21','ok':'B'},
 {'q':'In che citta gioca la Juventus?','A':'Milano','B':'Torino','C':'Roma','ok':'B'},
 {'q':'Quante sostituzioni si possono fare nel calcio (regola attuale)?','A':'3','B':'5','C':'7','ok':'B'},
 {'q':'Quale di questi e un gioco di carte?','A':'Scopa','B':'Pallavolo','C':'Tennis','ok':'A'},
 {'q':'Quanti lati ha un triangolo?','A':'4','B':'3','C':'5','ok':'B'},
 {'q':'Quale animale fa miao?','A':'Cane','B':'Mucca','C':'Gatto','ok':'C'},
 {'q':'Quanto fa 5 + 7?','A':'10','B':'12','C':'13','ok':'B'},
 {'q':'Quale colore ottieni mescolando blu e giallo?','A':'Verde','B':'Rosso','C':'Viola','ok':'A'},
]
if not os.path.exists('dati.json'):
    open('dati.json','w').write(json.dumps({'punti':{},'canale_votazioni':None,'canale_classifica':None,'messaggio_classifica_id':None,'settimana_corrente':'','mese_corrente':'','quiz_usati':[]}))
def carica():
    d=json.load(open('dati.json'))
    for k,v in {'punti':{},'canale_votazioni':None,'canale_classifica':None,'messaggio_classifica_id':None,'settimana_corrente':'','mese_corrente':'','quiz_usati':[]}.items():
        if k not in d: d[k]=v
    return d
def salva(d): open('dati.json','w').write(json.dumps(d, indent=4))
def controlla_reset(d):
    oggi=datetime.date.today(); sett=oggi.strftime('%Y-%W'); mese=oggi.strftime('%Y-%m')
    if d.get('settimana_corrente')!=sett:
        d['settimana_corrente']=sett
        for uid in d['punti']: d['punti'][uid]['settimanale']=0
    if d.get('mese_corrente')!=mese:
        d['mese_corrente']=mese
        for uid in d['punti']: d['punti'][uid]['mensile']=0
    return d
def aggiungi_punti(d, user, punti=3):
    d=controlla_reset(d); uid=str(user.id)
    if uid not in d['punti']: d['punti'][uid]={'nome':user.display_name,'punti':0,'settimanale':0,'mensile':0}
    d['punti'][uid]['punti']+=punti; d['punti'][uid]['settimanale']+=punti; d['punti'][uid]['mensile']+=punti; d['punti'][uid]['nome']=user.display_name
    return d
def testo_classifica(d, campo):
    arr=sorted(d['punti'].items(), key=lambda x: x[1].get(campo,0), reverse=True); txt=''
    for i,(uid,info) in enumerate(arr):
        if info.get(campo,0)>0: txt+=f"{i+1}. {info['nome']} - {info.get(campo,0)} punti"+NL
    return txt if txt else 'Ancora nessuno ha punti!'
async def aggiorna_classifica():
    d=controlla_reset(carica())
    if not d.get('canale_classifica'): return
    can=bot.get_channel(d['canale_classifica'])
    if not can: return
    em=discord.Embed(title='CLASSIFICHE', color=0xffd700)
    em.add_field(name='SETTIMANALE', value=testo_classifica(d,'settimanale'), inline=False)
    em.add_field(name='MENSILE', value=testo_classifica(d,'mensile'), inline=False)
    em.add_field(name='DEFINITIVA', value=testo_classifica(d,'punti'), inline=False)
    em.set_footer(text='Ogni risposta giusta = +3 punti')
    if d.get('messaggio_classifica_id'):
        try: m=await can.fetch_message(d['messaggio_classifica_id']); await m.edit(embed=em); salva(d); return
        except: pass
    m=await can.send(embed=em); d['messaggio_classifica_id']=m.id; salva(d)
@bot.command()
@commands.has_permissions(administrator=True)
async def set_votazioni(ctx, *, nome: str=''):
    pul=nome.replace('#','').replace(' ','').lower().strip(); can=None
    for ch in ctx.guild.text_channels:
        if ch.name.lower().replace(' ','')==pul or pul in ch.name.lower(): can=ch; break
    if not can: await ctx.send('Non trovo canale '+nome); return
    d=carica(); d['canale_votazioni']=can.id; salva(d); await ctx.send(f'Giochi SOLO in {can.mention}')
@bot.command()
@commands.has_permissions(administrator=True)
async def set_classifica(ctx, *, nome: str=''):
    pul=nome.replace('#','').replace(' ','').lower().strip(); can=None
    for ch in ctx.guild.text_channels:
        if ch.name.lower().replace(' ','')==pul or pul in ch.name.lower(): can=ch; break
    if not can: await ctx.send('Non trovo canale '+nome); return
    d=carica(); d['canale_classifica']=can.id; salva(d); await ctx.send(f'Classifiche SOLO in {can.mention}')
@bot.command()
async def classifica(ctx):
    d=controlla_reset(carica()); salva(d)
    em=discord.Embed(title='CLASSIFICHE', color=0xffd700)
    em.add_field(name='SETTIMANALE', value=testo_classifica(d,'settimanale'), inline=False)
    em.add_field(name='MENSILE', value=testo_classifica(d,'mensile'), inline=False)
    em.add_field(name='DEFINITIVA', value=testo_classifica(d,'punti'), inline=False)
    await ctx.send(embed=em)
@bot.command()
async def classifica_settimana(ctx):
    d=carica(); await ctx.send(embed=discord.Embed(title='CLASSIFICA SETTIMANALE', description=testo_classifica(d,'settimanale'), color=0x00ff00))
@bot.command()
async def classifica_mese(ctx):
    d=carica(); await ctx.send(embed=discord.Embed(title='CLASSIFICA MENSILE', description=testo_classifica(d,'mensile'), color=0x0099ff))
@bot.command()
async def stato(ctx):
    d=carica(); can=bot.get_channel(d.get('canale_votazioni')) if d.get('canale_votazioni') else None
    await ctx.send(f'Bot giochi acceso!'+NL+f'Canale giochi: {can.name if can else "NON SETTATO"}'+NL+'Niente partite, solo giochi ogni ora, 10 minuti per rispondere, +3 punti')
TEMPO_GIOCO_MINUTI = 10
async def manda_gioco():
    d=carica()
    if not d.get('canale_votazioni'): return
    can=bot.get_channel(d['canale_votazioni'])
    if not can: return
    disponibili=[i for i in range(len(DOMANDE)) if i not in d.get('quiz_usati',[])]
    if not disponibili: d['quiz_usati']=[]; disponibili=list(range(len(DOMANDE)))
    idx=random.choice(disponibili); dom=DOMANDE[idx]; d['quiz_usati'].append(idx); salva(d)
    em=discord.Embed(title='GIOCO! INDOVINA LA RISPOSTA', description=dom['q'], color=0xff00ff)
    em.add_field(name='A', value=dom['A'], inline=False)
    em.add_field(name='B', value=dom['B'], inline=False)
    em.add_field(name='C', value=dom['C'], inline=False)
    em.set_footer(text=f'Hai {TEMPO_GIOCO_MINUTI} minuti! Vota con A / B / C - Giusta = +3 punti')
    m=await can.send(embed=em)
    await m.add_reaction('🇦'); await m.add_reaction('🇧'); await m.add_reaction('🇨')
    await asyncio.sleep(TEMPO_GIOCO_MINUTI*60)
    await chiudi_gioco(m.id, can.id, dom)
async def chiudi_gioco(messaggio_id, canale_id, dom):
    can=bot.get_channel(canale_id)
    if not can: return
    try: mv=await can.fetch_message(messaggio_id)
    except: return
    mappa={'🇦':'A','🇧':'B','🇨':'C'}; giusta=dom['ok']; vincitori=[]
    for r in mv.reactions:
        if str(r.emoji) not in mappa: continue
        if mappa[str(r.emoji)]==giusta:
            async for u in r.users():
                if not u.bot: vincitori.append(u)
    d=carica()
    for u in vincitori: d=aggiungi_punti(d, u, 3)
    salva(d)
    nomi=', '.join([u.display_name for u in vincitori]) if vincitori else 'Nessuno'
    await can.send(f'TEMPO SCADUTO!'+NL+f"Domanda: {dom['q']}"+NL+f"Risposta giusta: {giusta} - {dom[giusta]}"+NL+f'Hanno indovinato: {nomi} (+3 punti)'+NL+'Nuovo gioco tra 1 ora!')
    await aggiorna_classifica()
@tasks.loop(minutes=60)
async def gioco_orario():
    await bot.wait_until_ready(); await manda_gioco()
@bot.command()
async def gioco(ctx):
    await ctx.send('Mando un gioco ora!'); await manda_gioco()
@bot.command()
async def quiz(ctx):
    await ctx.send('Mando un gioco ora!'); await manda_gioco()
@bot.event
async def on_ready():
    print(f'Bot online come {bot.user}')
    if not gioco_orario.is_running(): gioco_orario.start()
bot.run(TOKEN)
