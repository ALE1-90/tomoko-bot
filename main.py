import discord
from discord.ext import commands
import json, os, random, asyncio
from datetime import datetime

TOKEN = os.environ.get("TOKEN")
PREFIX = "t!"

DB = "db.json"
EV = "eventos.json"

def get_db():
    if not os.path.exists(DB):
        open(DB,"w").write("{}")
    return json.load(open(DB,"r"))

def save_db(d):
    json.dump(d, open(DB,"w"), indent=2)

def get_ev():
    if not os.path.exists(EV):
        open(EV,"w").write("{}")
    return json.load(open(EV,"r"))

def save_ev(d):
    json.dump(d, open(EV,"w"), indent=2)

def user(uid):
    db = get_db()
    if uid not in db:
        db[uid] = {"m":100,"b":0,"nv":1,"xp":0,"dia":"","trab":"","inv":[]}
        save_db(db)
    return db[uid]

def save_user(uid, u):
    db = get_db()
    db[uid] = u
    save_db(db)

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)

@bot.event
async def on_ready():
    print("Tomoko en linea! | " + str(bot.user))
    await bot.change_presence(activity=discord.Activity(type=discord.ActivityType.watching, name="t!ayuda"))

@bot.event
async def on_member_join(member):
    user(str(member.id))
    c = discord.utils.get(member.guild.text_channels, name="bienvenida") or member.guild.system_channel
    if c:
        e = discord.Embed(title="Bienvenido " + member.display_name, description=member.mention + " llego!\nTienes 100 monedas. Usa t!ayuda", color=0xFF69B4)
        await c.send(embed=e)

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandOnCooldown):
        await ctx.send("Espera " + str(round(error.retry_after)) + "s")
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("Sin permiso.")

@bot.command(name="saldo", aliases=["bal"])
async def saldo(ctx, m: discord.Member = None):
    t = m or ctx.author
    u = user(str(t.id))
    e = discord.Embed(title="Billetera de " + t.display_name, color=0xFFD700)
    e.add_field(name="En mano", value=str(u["m"]) + " monedas", inline=True)
    e.add_field(name="Banco",   value=str(u["b"]) + " monedas", inline=True)
    e.add_field(name="Nivel",   value="Nv " + str(u["nv"]) + " | XP " + str(u["xp"]) + "/" + str(u["nv"]*100), inline=True)
    e.set_thumbnail(url=t.display_avatar.url)
    await ctx.send(embed=e)

@bot.command(name="diario", aliases=["daily"])
async def diario(ctx):
    uid = str(ctx.author.id)
    u = user(uid)
    hoy = datetime.now().strftime("%Y-%m-%d")
    if u["dia"] == hoy:
        return await ctx.send("Ya reclamaste hoy. Vuelve manana!")
    r = random.randint(100,300) + 50*u["nv"]
    u["m"] += r
    u["dia"] = hoy
    save_user(uid, u)
    e = discord.Embed(title="Recompensa Diaria!", description=ctx.author.mention + " recibio " + str(r) + " monedas!", color=0x00FF7F)
    await ctx.send(embed=e)

@bot.command(name="trabajar", aliases=["work"])
async def trabajar(ctx):
    uid = str(ctx.author.id)
    u = user(uid)
    ahora = datetime.now().strftime("%Y-%m-%d %H")
    if u["trab"] == ahora:
        return await ctx.send("Ya trabajaste esta hora. Vuelve en 1 hora.")
    trabajos = [("Programador",150,300),("Chef",100,250),("Artista",120,280),("Musico",130,270)]
    t, mn, mx = random.choice(trabajos)
    s = random.randint(mn, mx)
    u["m"] += s
    u["trab"] = ahora
    u["xp"] += 15
    if u["xp"] >= u["nv"]*100:
        u["nv"] += 1
        u["xp"] = 0
        u["m"] += u["nv"]*50
        await ctx.send("SUBISTE AL NIVEL " + str(u["nv"]) + "! +" + str(u["nv"]*50) + " monedas bonus!")
    save_user(uid, u)
    e = discord.Embed(title="Trabajo: " + t, description=ctx.author.mention + " gano " + str(s) + " monedas!", color=0x1E90FF)
    await ctx.send(embed=e)

@bot.command(name="depositar", aliases=["dep"])
async def depositar(ctx, cantidad: str):
    uid = str(ctx.author.id)
    u = user(uid)
    n = u["m"] if cantidad == "todo" else int(cantidad)
    if n <= 0 or n > u["m"]:
        return await ctx.send("No tienes suficientes monedas.")
    u["m"] -= n
    u["b"] += n
    save_user(uid, u)
    await ctx.send("Depositaste " + str(n) + " monedas. Banco: " + str(u["b"]))

@bot.command(name="retirar", aliases=["ret"])
async def retirar(ctx, cantidad: str):
    uid = str(ctx.author.id)
    u = user(uid)
    n = u["b"] if cantidad == "todo" else int(cantidad)
    if n <= 0 or n > u["b"]:
        return await ctx.send("No tienes suficiente en el banco.")
    u["b"] -= n
    u["m"] += n
    save_user(uid, u)
    await ctx.send("Retiraste " + str(n) + " monedas. En mano: " + str(u["m"]))

@bot.command(name="transferir", aliases=["pagar"])
async def transferir(ctx, dest: discord.Member, n: int):
    uid = str(ctx.author.id)
    u = user(uid)
    if u["m"] < n:
        return await ctx.send("No tienes suficientes monedas.")
    u2 = user(str(dest.id))
    u["m"] -= n
    u2["m"] += n
    save_user(uid, u)
    save_user(str(dest.id), u2)
    await ctx.send(ctx.author.mention + " envio " + str(n) + " monedas a " + dest.mention)

@bot.command(name="robar", aliases=["rob"])
@commands.cooldown(1, 300, commands.BucketType.user)
async def robar(ctx, victima: discord.Member):
    if victima.id == ctx.author.id:
        return await ctx.send("No puedes robarte a ti mismo.")
    l = user(str(ctx.author.id))
    v = user(str(victima.id))
    if v["m"] < 50:
        return await ctx.send(victima.display_name + " no tiene suficientes monedas.")
    if random.random() < 0.45:
        n = random.randint(50, min(300, v["m"]))
        l["m"] += n
        v["m"] -= n
        save_user(str(ctx.author.id), l)
        save_user(str(victima.id), v)
        await ctx.send(ctx.author.mention + " robo " + str(n) + " monedas a " + victima.mention + "!")
    else:
        multa = random.randint(50, 150)
        l["m"] = max(0, l["m"] - multa)
        save_user(str(ctx.author.id), l)
        await ctx.send(ctx.author.mention + " fallo al robar. Multa: " + str(multa) + " monedas.")

@bot.command(name="ruleta", aliases=["apostar"])
async def ruleta(ctx, cantidad: str):
    uid = str(ctx.author.id)
    u = user(uid)
    n = u["m"] if cantidad == "todo" else int(cantidad)
    if n <= 0 or n > u["m"]:
        return await ctx.send("Cantidad invalida.")
    r = random.random()
    if r < 0.45:
        u["m"] += n
        msg = "GANASTE! +" + str(n) + " monedas"
    elif r < 0.55:
        u["m"] += n*2
        msg = "JACKPOT! +" + str(n*2) + " monedas"
    else:
        u["m"] -= n
        msg = "Perdiste... -" + str(n) + " monedas"
    save_user(uid, u)
    await ctx.send(msg + "\nSaldo: " + str(u["m"]) + " monedas")

@bot.command(name="tienda", aliases=["shop"])
async def tienda(ctx):
    items = [("Flor Sakura",200),("Cafe Magico",350),("Lazo Seda",500),("Dango",150),("Estrella VIP",1500),("Joystick",800),("Zorro Mistico",2500),("Cristal Eterno",5000)]
    e = discord.Embed(title="Tienda de Tomoko", description="t!comprar [nombre]", color=0xFF69B4)
    for nombre, precio in items:
        e.add_field(name=nombre, value=str(precio) + " monedas", inline=True)
    await ctx.send(embed=e)

@bot.command(name="comprar", aliases=["buy"])
async def comprar(ctx, *, nombre: str):
    uid = str(ctx.author.id)
    u = user(uid)
    items = {"flor sakura":200,"cafe magico":350,"lazo seda":500,"dango":150,"estrella vip":1500,"joystick":800,"zorro mistico":2500,"cristal eterno":5000}
    k = next((k for k in items if nombre.lower() in k), None)
    if not k:
        return await ctx.send("Item no encontrado. Usa t!tienda")
    if u["m"] < items[k]:
        return await ctx.send("No tienes suficientes monedas. Necesitas " + str(items[k]))
    u["m"] -= items[k]
    u["inv"].append(k)
    save_user(uid, u)
    await ctx.send("Compraste " + k + "! Monedas restantes: " + str(u["m"]))

@bot.command(name="inventario", aliases=["inv"])
async def inventario(ctx, m: discord.Member = None):
    t = m or ctx.author
    u = user(str(t.id))
    e = discord.Embed(title="Inventario de " + t.display_name, color=0x9370DB)
    e.description = "\n".join(u["inv"]) if u["inv"] else "Vacio. Usa t!tienda!"
    await ctx.send(embed=e)

@bot.command(name="top", aliases=["ranking"])
async def top(ctx):
    db = get_db()
    r = sorted(db.items(), key=lambda x: x[1]["m"]+x[1]["b"], reverse=True)[:10]
    e = discord.Embed(title="TOP 10 Riqueza", color=0xFFD700)
    desc = ""
    for i, (uid, d) in enumerate(r):
        mb = ctx.guild.get_member(int(uid))
        n = mb.display_name if mb else "Usuario"
        desc += str(i+1) + ". " + n + " - " + str(d["m"]+d["b"]) + " monedas\n"
    e.description = desc or "Sin datos."
    await ctx.send(embed=e)

@bot.command(name="perfil")
async def perfil(ctx, m: discord.Member = None):
    t = m or ctx.author
    u = user(str(t.id))
    e = discord.Embed(title="Perfil de " + t.display_name, color=0xFF69B4)
    e.set_thumbnail(url=t.display_avatar.url)
    e.add_field(name="Nivel",   value=str(u["nv"]), inline=True)
    e.add_field(name="XP",      value=str(u["xp"]) + "/" + str(u["nv"]*100), inline=True)
    e.add_field(name="Monedas", value=str(u["m"]), inline=True)
    e.add_field(name="Banco",   value=str(u["b"]), inline=True)
    e.add_field(name="Total",   value=str(u["m"]+u["b"]), inline=True)
    e.add_field(name="Items",   value=str(len(u["inv"])), inline=True)
    await ctx.send(embed=e)

@bot.command(name="dado")
async def dado(ctx, caras: int = 6):
    await ctx.send(ctx.author.mention + " tiro un dado de " + str(caras) + " caras. Salio: " + str(random.randint(1,caras)))

@bot.command(name="8ball", aliases=["pregunta"])
async def bola8(ctx, *, p: str):
    r = ["Si!","Por supuesto!","Quizas...","No estoy segura","No creo.","Definitivamente no.","Si, claro!","Mejor no."]
    e = discord.Embed(title="Bola Magica", color=0x4B0082)
    e.add_field(name="Pregunta",  value=p, inline=False)
    e.add_field(name="Respuesta", value=random.choice(r), inline=False)
    await ctx.send(embed=e)

@bot.command(name="crear_evento")
@commands.has_permissions(manage_events=True)
async def crear_evento(ctx):
    def ck(m): return m.author == ctx.author and m.channel == ctx.channel
    await ctx.send("Como se llama el evento?")
    try:
        nombre = (await bot.wait_for("message", check=ck, timeout=60)).content
    except: return await ctx.send("Tiempo agotado.")
    await ctx.send("Descripcion del evento?")
    try:
        desc = (await bot.wait_for("message", check=ck, timeout=60)).content
    except: return await ctx.send("Tiempo agotado.")
    await ctx.send("Fecha? (DD/MM/YYYY HH:MM)")
    try:
        fecha = datetime.strptime((await bot.wait_for("message", check=ck, timeout=60)).content, "%d/%m/%Y %H:%M")
    except: return await ctx.send("Fecha invalida o tiempo agotado.")
    await ctx.send("Premio?")
    try:
        premio = (await bot.wait_for("message", check=ck, timeout=60)).content
    except: return await ctx.send("Tiempo agotado.")
    ev = get_ev()
    eid = str(len(ev)+1)
    ev[eid] = {"nombre":nombre,"desc":desc,"fecha":fecha.strftime("%d/%m/%Y %H:%M"),"premio":premio,"server":str(ctx.guild.id),"participantes":[],"activo":True}
    save_ev(ev)
    e = discord.Embed(title="Evento Creado: " + nombre, description=desc, color=0xFF1493)
    e.add_field(name="Fecha",  value=fecha.strftime("%d/%m/%Y %H:%M"), inline=True)
    e.add_field(name="Premio", value=premio, inline=True)
    e.add_field(name="ID",     value="#" + eid, inline=True)
    e.set_footer(text="Usa t!unirse_evento " + eid + " para participar")
    await ctx.send(embed=e)

@bot.command(name="eventos")
async def ver_eventos(ctx):
    ev = get_ev()
    ac = {k:v for k,v in ev.items() if v.get("activo") and v["server"]==str(ctx.guild.id)}
    if not ac:
        return await ctx.send("No hay eventos activos. Usa t!crear_evento")
    e = discord.Embed(title="Eventos Activos", color=0xFF69B4)
    for eid, v in ac.items():
        e.add_field(name="#" + eid + " - " + v["nombre"], value="Fecha: " + v["fecha"] + "\nPremio: " + v["premio"] + "\nParticipantes: " + str(len(v["participantes"])), inline=False)
    await ctx.send(embed=e)

@bot.command(name="unirse_evento")
async def unirse_evento(ctx, eid: str):
    ev = get_ev()
    uid = str(ctx.author.id)
    if eid not in ev: return await ctx.send("Evento no encontrado.")
    if not ev[eid]["activo"]: return await ctx.send("Evento terminado.")
    if uid in ev[eid]["participantes"]: return await ctx.send("Ya estas inscrito!")
    ev[eid]["participantes"].append(uid)
    save_ev(ev)
    await ctx.send(ctx.author.mention + " se unio al evento " + ev[eid]["nombre"] + "!")

@bot.command(name="cerrar_evento")
@commands.has_permissions(manage_events=True)
async def cerrar_evento(ctx, eid: str, ganador: discord.Member = None):
    ev = get_ev()
    if eid not in ev: return await ctx.send("Evento no encontrado.")
    ev[eid]["activo"] = False
    if not ganador and ev[eid]["participantes"]:
        ganador = ctx.guild.get_member(int(random.choice(ev[eid]["participantes"])))
    save_ev(ev)
    msg = "Evento " + ev[eid]["nombre"] + " finalizado!\nPremio: " + ev[eid]["premio"]
    if ganador: msg += "\nGANADOR: " + ganador.mention
    await ctx.send(msg)

@bot.command(name="ayuda", aliases=["help"])
async def ayuda(ctx):
    e = discord.Embed(title="Tomoko Bot | Prefijo: t!", color=0xFF69B4)
    e.add_field(name="ECONOMIA", value="t!saldo | t!diario | t!trabajar\nt!depositar | t!retirar | t!transferir\nt!robar | t!ruleta | t!tienda\nt!comprar | t!inventario | t!top | t!perfil", inline=False)
    e.add_field(name="EVENTOS",  value="t!crear_evento | t!eventos\nt!unirse_evento [ID] | t!cerrar_evento [ID]", inline=False)
    e.add_field(name="DIVERSION",value="t!dado | t!8ball [pregunta]", inline=False)
    await ctx.send(embed=e)

print("Iniciando Tomoko...")
bot.run(TOKEN)
