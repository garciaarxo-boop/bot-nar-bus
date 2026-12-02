from flask import Flask
from threading import Thread
import os

app = Flask(__name__)
@app.route('/')
def home():
    return "Bot en linea!"

def run_web():
    app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 10000)))

Thread(target=run_web, daemon=True).start()

import discord
from discord.ext import commands
import os

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)
datos = {}

# ID DE TU CANAL #salidas - NAR BUS
CANAL_PLANTILLA = 1577527356359180332

CIUDADES = ["Pichilemu", "Santiago", "Talca", "Chillán", "San Carlos", "Curicó", "Linares", "San Fernando", "Rancagua"]

class CiudadView(discord.ui.View):
    def __init__(self, tipo):
        super().__init__(timeout=None)
        self.tipo = tipo
        for i, ciudad in enumerate(CIUDADES):
            fila = 0 if i < 5 else 1
            btn = discord.ui.Button(label=ciudad, style=discord.ButtonStyle.primary, row=fila)
            btn.callback = self.hacer_callback(ciudad)
            self.add_item(btn)

    def hacer_callback(self, ciudad):
        async def callback(interaction: discord.Interaction):
            if self.tipo == "origen":
                datos['origen'] = ciudad
                await interaction.response.edit_message(content=f"🚌 **PLANTILLA DE RUTA**\n\n📍 Origen: **{ciudad}**\n\n¿Para dónde vas? - Destino", view=CiudadView("destino"))
            else:
                datos['destino'] = ciudad
                await interaction.response.edit_message(content=f"🚌 **PLANTILLA DE RUTA**\n\n📍 Origen: {datos['origen']}\n📍 Destino: **{ciudad}**\n\n¿A qué hora sales? - Hora de salida", view=HoraView("salida"))
        return callback

class HoraView(discord.ui.View):
    def __init__(self, tipo):
        super().__init__(timeout=None)
        self.tipo = tipo
        for h in range(24):
            hora = f"{h:02d}:00"
            fila = h // 5
            btn = discord.ui.Button(label=hora, style=discord.ButtonStyle.secondary, row=fila)
            btn.callback = self.hacer_callback(hora)
            self.add_item(btn)

    def hacer_callback(self, hora):
        async def callback(interaction: discord.Interaction):
            if self.tipo == "salida":
                datos['salida'] = hora
                await interaction.response.edit_message(content=f"🚌 **PLANTILLA DE RUTA**\n\n📍 {datos['origen']} -> {datos['destino']}\n🕐 Salida: **{hora}**\n\n¿A qué hora llegas? - Hora de llegada", view=HoraView("llegada"))
            else:
                datos['llegada'] = hora
                await interaction.response.edit_message(content=f"🚌 **PLANTILLA DE RUTA**\n\n📍 {datos['origen']} -> {datos['destino']}\n🕐 Salida: {datos['salida']} - Llegada: **{hora}**\n\n¿Qué clase es?", view=ClaseView())
        return callback

class ClaseView(discord.ui.View):
    @discord.ui.button(label="Salón Cama", style=discord.ButtonStyle.success)
    async def cama(self, interaction, button):
        datos['clase'] = "Salón Cama"
        await mostrar_resumen(interaction)
    @discord.ui.button(label="Salón Semi Cama", style=discord.ButtonStyle.success)
    async def semicama(self, interaction, button):
        datos['clase'] = "Salón Semi Cama"
        await mostrar_resumen(interaction)
    @discord.ui.button(label="Salón Cama Premium", style=discord.ButtonStyle.success)
    async def premium(self, interaction, button):
        datos['clase'] = "Salón Cama Premium"
        await mostrar_resumen(interaction)

class MaquinaView(discord.ui.View):
    def __init__(self):
        super().__init__()
        options = [discord.SelectOption(label=f"E-{i:02d}", value=f"E-{i:02d}") for i in range(1, 28)]
        self.select = discord.ui.Select(placeholder="N° MÁQUINA - Busca tu numeración...", options=options)
        self.select.callback = self.elegir
        self.add_item(self.select)

    async def elegir(self, interaction: discord.Interaction):
        datos['maquina'] = self.select.values[0]
        await mostrar_resumen(interaction)
from PIL import Image, ImageDraw, ImageFont
import io

def crear_imagen_asientos(datos, libres):
    logo = Image.open("logo.jpg").convert("RGB")
    W, H = 1080, 1600
    bg = Image.new("RGB", (W, H), (0, 0, 0))
    draw = ImageDraw.Draw(bg)

    # Logo
    lw, lh = logo.size
    new_w = 700
    new_h = int(lh * new_w / lw)
    logo_r = logo.resize((new_w, new_h))
    bg.paste(logo_r, ((W - new_w)//2, 30))
    y = 30 + new_h + 20

    fb = ImageFont.truetype("DejaVuSans-Bold.ttf", 38)
    fn = ImageFont.truetype("DejaVuSans-Bold.ttf", 32)
    fs = ImageFont.truetype("DejaVuSans-Bold.ttf", 26)
    fsmall = ImageFont.truetype("DejaVuSans.ttf", 24)

    draw.line([(80, y), (W-80, y)], fill=(255, 200, 0), width=4); y += 25
    draw.text((80, y), "RUTA CONFIRMADA", font=fb, fill=(255,255,255)); y += 55
    draw.text((80, y), f"{datos['origen']}  ->  {datos['destino']}", font=fn, fill=(255,200,0)); y += 50
    draw.text((80, y), f"Salida: {datos['salida']}    Llegada: {datos['llegada']}", font=fsmall, fill=(220,220,220)); y += 40
    draw.text((80, y), "Salon Cama - 43 Asientos", font=fsmall, fill=(180,180,180)); y += 50
    draw.text((80, y), "ASIENTOS", font=fb, fill=(255,255,255)); y += 60

    cols = 4
    cell_w = (W-160)//cols
    cell_h = 62
    for i in range(1, 44):
        col = (i-1) % cols
        row = (i-1) // cols
        x = 80 + col*cell_w
        yy = y + row*cell_h
        if i in libres:
            draw.rounded_rectangle([x, yy, x+cell_w-12, yy+48], radius=10, fill=(20,120,50))
            txt = f"{i:02}  LIBRE"
        else:
            draw.rounded_rectangle([x, yy, x+cell_w-12, yy+48], radius=10, fill=(45,45,45))
            txt = f"{i:02}  OCUPADO"
        draw.text((x+12, yy+10), txt, font=fs, fill=(255,255,255))

    buf = io.BytesIO()
    bg.save(buf, format="PNG")
    buf.seek(0)
    return buf
class FinalView(discord.ui.View):
    @discord.ui.button(label="Confirmar ruta", style=discord.ButtonStyle.success)
    async def confirmar(self, interaction, button):
        import random
        cantidad_libres = random.randint(1, 6)
        libres = random.sample(range(1, 44), cantidad_libres)

        imagen = crear_imagen_asientos(datos, libres)
        archivo = discord.File(imagen, filename="ruta.png")

        await interaction.response.edit_message(content="✅ Ruta lanzada", view=None)
        await interaction.followup.send(file=archivo)
       
    @discord.ui.button(label="Cancelar ruta", style=discord.ButtonStyle.danger)
    async def cancelar(self, interaction, button):
        await interaction.response.edit_message(content="❌ **Ruta cancelada**\n\nEscribe `/ruta` de nuevo para crear otra.", view=None)
    
    @discord.ui.button(label="Programar ruta", style=discord.ButtonStyle.primary)
    async def programar(self, interaction, button):
        texto = f"🕐 **RUTA PROGRAMADA**\n\n📍 Origen: {datos['origen']}\n📍 Destino: {datos['destino']}\n🕐 Hora de salida: {datos['salida']}\n🕐 Hora de llegada: {datos['llegada']}\n🛋️ Clase: {datos['clase']}\n\n⏳ Quedó programada"
        await interaction.response.edit_message(content=texto, view=None)

async def mostrar_resumen(interaction):
    texto = f"🚌 **PLANTILLA DE RUTA**\n\n📍 Origen: {datos['origen']}\n📍 Destino: {datos['destino']}\n🕐 Hora de salida: {datos['salida']}\n🕐 Hora de llegada: {datos['llegada']}\n🛋️ Clase: {datos['clase']}\n\n¿Qué quieres hacer?"
    await interaction.response.edit_message(content=texto, view=FinalView())

@bot.event
async def on_ready():
    await bot.tree.sync()
    print("Bot listo")

@bot.tree.command(name="ruta", description="Crear plantilla de ruta")
async def ruta(interaction: discord.Interaction):
    if interaction.channel.id != CANAL_PLANTILLA:
        await interaction.response.send_message("❌ Este comando solo se puede usar en #salidas", ephemeral=True)
        return
    await interaction.response.send_message("🚌 **PLANTILLA DE RUTA**\n\n¿De dónde sales? - Origen", view=CiudadView("origen"))

bot.run(os.environ['TOKEN'])
