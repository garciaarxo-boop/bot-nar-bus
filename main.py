import discord
from discord.ext import commands
import io, os, asyncio, re
from PIL import Image, ImageDraw, ImageFont

# ================= CONFIG =================
CANAL_PASAJEROS_ID = 1577672228395286700
CANAL_PLANILLA_ID = 1577527356359180332
# ===========================================

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)
datos_ruta = {}

DESTINOS = ["Santiago", "Rancagua", "San Fernando", "Pichilemu", "Curicó", "Talca", "Linares", "San Carlos", "Chillán"]
MAQUINAS = [f"E-{i}" for i in range(1, 31)]
TIPOS_SALON = ["Salón Cama", "Semi Cama", "Cama Premium", "Clásico"]

def fuente(tam, bold=False):
    for n in (["arialbd.ttf","arial.ttf"] if bold else ["arial.ttf","DejaVuSans.ttf"]):
        try:
            return ImageFont.truetype(n, tam)
        except:
            continue
    return ImageFont.load_default()

def validar_hora_24h(texto):
    texto = texto.strip().replace(".", ":").replace(" ", "")
    m = re.match(r"^(\d{1,2}):(\d{2})$", texto)
    if not m:
        return None
    h, mi = int(m.group(1)), int(m.group(2))
    if h < 0 or h > 23 or mi < 0 or mi > 59:
        return None
    return f"{h:02d}:{mi:02d}"

def get_foto_maquina(bus):
    for ext in ["png", "jpg", "jpeg"]:
        ruta = f"maquinas/{bus}.{ext}"
        if os.path.exists(ruta):
            return ruta
    return "logo.png"

def pegar_logo(img, ancho, x, y):
    try:
        logo = Image.open("logo.png").convert("RGB")
        alto = int(logo.height * ancho / logo.width)
        logo = logo.resize((ancho, alto))
        img.paste(logo, (x, y))
        return alto
    except:
        return 0

# ============ PLANILLA ============
def crear_imagen_planilla(datos, libres):
    W, H = 1000, 1320
    img = Image.new("RGB", (W, H), (0,0,0))
    draw = ImageDraw.Draw(img)
    f_titulo = fuente(48, True)
    f_grande = fuente(36, True)
    f_normal = fuente(28)
    try:
        foto = Image.open(get_foto_maquina(datos['bus'])).convert("RGB").resize((W, 450))
        img.paste(foto, (0, 0))
    except:
        pass
    pegar_logo(img, 300, 20, 20)
    draw.text((80, 470), "PLANILLA DE RUTA", fill=(255,255,255), font=f_titulo)
    draw.text((80, 530), f"{datos['origen']}  ->  {datos['destino']}  |  {datos['bus']}", fill=(255,255,255), font=f_grande)
    y = 620
    draw.rounded_rectangle([50, y, W-50, H-80], radius=30, fill=(255,255,255))
    y2 = y+30
    filas = [
        ("Fecha:", datos['fecha']),
        ("Hora Salida:", f"{datos['hora']} hrs"),
        ("Maquina:", datos['bus']),
        ("Tipo Salón:", datos.get('salon', 'Salón Cama')),
        ("Conductor:", datos['conductor']),
        ("Asientos Libres:", f"{len(libres)} / 43"),
        ("Libres:", ", ".join(map(str, sorted(libres)))),
    ]
    for et, val in filas:
        draw.rounded_rectangle([90, y2, W-90, y2+68], radius=14, fill=(240,243,247))
        draw.text((115, y2+16), et, fill=(80,80,80), font=f_normal)
        draw.text((380, y2+16), val, fill=(0,0,0), font=f_grande)
        y2 += 82
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf

# ============ PASAJEROS ============
def crear_imagen_pasajeros(datos, libres):
    W, H = 1000, 1550
    img = Image.new("RGB", (W, H), (0,0,0))
    draw = ImageDraw.Draw(img)
    f_titulo = fuente(38, True)
    f_sub = fuente(26, True)
    f_normal = fuente(24)
    f_chica = fuente(20)
    f_asiento = fuente(22, True)
    try:
        foto = Image.open(get_foto_maquina(datos['bus'])).convert("RGB").resize((W, 380))
        img.paste(foto, (0, 0))
    except:
        pass
    pegar_logo(img, 280, 15, 15)
    draw.text((60, 400), f"{datos['origen']}  ->  {datos['destino']}", fill=(255,255,255), font=f_titulo)
    draw.text((60, 450), f"Fecha: {datos['fecha']}  Hora: {datos['hora']} hrs  |  {datos['bus']}", fill=(220,220,220), font=f_normal)
    draw.text((60, 490), f"Tipo Salón: {datos.get('salon', 'Salón Cama')}  |  Libres: {len(libres)} / 43", fill=(80,220,120), font=f_sub)
    draw.text((60, 520), f"Conductor: {datos['conductor']}", fill=(220,220,220), font=f_normal)
    y_leg = 560
    draw.rounded_rectangle([30,y_leg,190,y_leg+35], radius=10, fill=(35,180,80))
    draw.text((55,y_leg+7),"LIBRE", fill=(255,255,255), font=f_chica)
    draw.rounded_rectangle([210,y_leg,390,y_leg+35], radius=10, fill=(210,55,55))
    draw.text((235,y_leg+7),"OCUPADO", fill=(255,255,255), font=f_chica)
    bus_x0, bus_y0 = 30, 610
    bus_x1, bus_y1 = W-30, H-60
    draw.rounded_rectangle([bus_x0,bus_y0,bus_x1,bus_y1], radius=35, fill=(255,255,255))
    draw.rounded_rectangle([bus_x0+40,bus_y0+25,bus_x0+240,bus_y0+95], radius=15, fill=(230,235,240))
    draw.text((bus_x0+60,bus_y0+45),"CHOFER", fill=(50,50,50), font=f_chica)
    draw.rounded_rectangle([bus_x1-240,bus_y0+25,bus_x1-40,bus_y0+95], radius=15, fill=(230,235,240))
    draw.text((bus_x1-210,bus_y0+45),"PUERTA", fill=(50,50,50), font=f_chica)
    asiento = 1
    fila_y = bus_y0+140
    col_xs = [bus_x0+60, bus_x0+230, bus_x0+520, bus_x0+690]
    draw.rectangle([bus_x0+400,bus_y0+140,bus_x0+500,bus_y1-120], fill=(245,247,250))
    for fila in range(11):
        for col in range(4):
            if asiento > 43:
                break
            if fila == 10 and col == 3:
                x = col_xs[col]
                draw.rounded_rectangle([x,fila_y,x+150,fila_y+75], radius=15, fill=(200,210,220))
                draw.text((x+35,fila_y+20),"BANO", fill=(60,60,60), font=f_chica)
                asiento += 1
                continue
            x = col_xs[col]
            libre = asiento in libres
            color = (35,180,80) if libre else (210,55,55)
            draw.rounded_rectangle([x,fila_y,x+150,fila_y+75], radius=18, fill=color)
            draw.text((x+55,fila_y+30), str(asiento), fill=(255,255,255), font=f_asiento)
            asiento += 1
        fila_y += 90
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf

async def lanzar_ruta(datos):
    import random as _r
    libres = _r.sample(range(1,44), _r.randint(2,7))
    canal_planilla = bot.get_channel(CANAL_PLANILLA_ID)
    if canal_planilla:
        await canal_planilla.send(f"🚌 **PLANILLA - {datos['origen']} -> {datos['destino']}** | {datos['fecha']} {datos['hora']} hrs | {datos['bus']} | {datos.get('salon','')}", file=discord.File(crear_imagen_planilla(datos, libres), filename="planilla.png"))
    canal_pasajeros = bot.get_channel(CANAL_PASAJEROS_ID)
    if canal_pasajeros:
        await canal_pasajeros.send(f"🚌 **{datos['origen']} -> {datos['destino']}**\n📅 {datos['fecha']} | 🕐 {datos['hora']} hrs | 🚌 {datos['bus']} | 💺 {datos.get('salon','')}\n💺 {len(libres)} libres", file=discord.File(crear_imagen_pasajeros(datos, libres), filename="pasajeros.png"))

# ============ VISTAS / MENUS ============
class SeleccionView(discord.ui.View):
    def __init__(self, user_id):
        super().__init__(timeout=300)
        datos_ruta.setdefault(user_id, {"conductor": ""})
        self.add_item(OrigenSelect())
        self.add_item(DestinoSelect())
        self.add_item(MaquinaSelect())
        self.add_item(SalonSelect())
    @discord.ui.button(label="Continuar -> Fecha y Hora", style=discord.ButtonStyle.green)
    async def
