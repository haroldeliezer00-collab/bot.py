from datetime import datetime, timedelta
import json
import logging
import os
import random
import re
import socket
import sqlite3
from threading import Thread
import time
import traceback
from apscheduler.schedulers.background import BackgroundScheduler
from bs4 import BeautifulSoup
from flask import Flask, jsonify, request
import requests
import urllib3.util.connection as urllib3_cn


# Forzar IPv4 en toda la aplicación
def allowed_gai_family():
  return socket.AF_INET


urllib3_cn.allowed_gai_family = allowed_gai_family

import telebot
from telebot.types import InlineKeyboardButton, InlineKeyboardMarkup
import urllib3

# Configuración de logging profesional para Render
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()],
)

logging.getLogger("TeleBot").setLevel(logging.CRITICAL)

# Forzar la zona horaria de Venezuela de forma segura
os.environ["TZ"] = "America/Caracas"
try:
  time.tzset()
except Exception as e:
  logging.warning(f"⚠️ Nota sobre tzset: {e}")

# Desactivar advertencias de certificados SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Credenciales, Puente Cloudflare y canal principal configurado
TOKEN = os.environ.get(
    "TELEGRAM_TOKEN", "8733552499:AAHt-U4OjLBH4mSNU0E4CXEYpz4gnSbVYak"
)
TG_API_BASE = "https://telegram-harold.criptoanubis.workers.dev"
CANAL = "@resultadosagharoldjose"
ENLACE_CANAL = "https://t.me/resultadosagharoldjose"
ENLACE_POLLAS = "https://t.me/pollasydupletas"
ENLACE_PORTAL_APP = "https://portal-agencia-harold.pages.dev/"

bot = telebot.TeleBot(TOKEN, threaded=False)
scheduler = BackgroundScheduler(timezone="America/Caracas")

API_RESULTADOS_WORKER = "https://api-resultados-harold.agharoldjose.workers.dev"
URL_LOTERIA = "https://lotery.winbigvzla.com/resultados"
URL_BCV = "https://www.bcv.org.ve/"
STATE_FILE = "bot_state.json"
DB_FILE = "bot_results.db"

# Sesión HTTP idéntica a un navegador limpio
http_session = requests.Session()
http_session.headers.update({
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        " (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-VE,es;q=0.9,en;q=0.8",
    "Referer": "https://lotery.winbigvzla.com/",
})

# Lista oficial de loterías de Winbig para extracción precisa
LOTERIAS_WINBIG = [
    ("LOTTO ACTIVO", ["LOTTO ACTIVO"]),
    ("LA GRANJITA", ["LA GRANJITA"]),
    ("GUACA ACTIVA", ["GUACA ACTIVA"]),
    ("MEGA GUACA", ["MEGA GUACA"]),
    ("GUACHARO ACTIVO", ["GUACHARO ACTIVO", "GUÁCHARO ACTIVO"]),
    ("EL GUACHARITO MILLONARIO", ["EL GUACHARITO MILLONARIO"]),
    ("RULETA ROYAL", ["RULETA ROYAL"]),
    ("SELVA PLUS", ["SELVA PLUS"]),
    ("LOTTO ACTIVO RD INT", ["LOTTO ACTIVO RD INT"]),
    ("GRANJA MILLONARIA", ["GRANJA MILLONARIA"]),
    ("CONDOR GANA", ["CONDOR GANA", "CÓNDOR GANA"]),
    ("CENTENA ANIMAL", ["CENTENA ANIMAL"]),
    ("CENTENA PLUS", ["CENTENA PLUS"]),
    ("LOTTO ACTIVO RDOMINICANA", ["LOTTO ACTIVO RDOMINICANA", "LOTTO ACTIVO DOMINICANA"]),
    ("RULETA ACTIVA", ["RULETA ACTIVA"]),
    ("LOTTO CHAIMA", ["LOTTO CHAIMA"]),
    ("CAZALOTON", ["CAZALOTON", "CAZALOTÓN"]),
    ("CHANCE ANIMAL", ["CHANCE ANIMAL"]),
    ("LA RICACHONA", ["LA RICACHONA"]),
    ("TROPIGANA", ["TROPIGANA"]),
    ("FRUITAGANA", ["FRUITAGANA"]),
    ("GRANJITA PLUS", ["GRANJITA PLUS"]),
    ("GRANJAZO", ["GRANJAZO"]),
    ("PANDA PLUS", ["PANDA PLUS"]),
    ("MEGA ANIMAL", ["MEGA ANIMAL"]),
    ("MONJE MILLONARIO", ["MONJE MILLONARIO"]),
    ("LOTTO GATO", ["LOTTO GATO"]),
    ("GATAZO", ["GATAZO"]),
    ("ZOOLOGICO ACTIVO", ["ZOOLOGICO ACTIVO", "ZOOLÓGICO ACTIVO"]),
    ("LOTOANIMALITO", ["LOTOANIMALITO", "LOTTO ANIMALITO"]),
    ("LOTTO PANTERA", ["LOTTO PANTERA"]),
    ("LOTTO REAL", ["LOTTO REAL"]),
    ("LOTTO LA QUINTA", ["LOTTO LA QUINTA"]),
    ("RULETON PERU", ["RULETON PERU", "RULETÓN PERÚ"]),
    ("LOTTOMAX", ["LOTTOMAX"]),
    ("RULETON COLOMBIA", ["RULETON COLOMBIA", "RULETÓN COLOMBIA"]),
    ("RULETON VENEZUELA", ["RULETON VENEZUELA", "RULETÓN VENEZUELA"]),
    ("CALAMAR A", ["CALAMAR A"]),
    ("CALAMAR B", ["CALAMAR B"]),
]

# Control estricto anti-duplicados y memoria
primera_ejecucion = False
ultima_hora_polla = None
servicios_iniciados = False

taquilla_activa_hoy = False
imagen_taquilla_file_id = None
imagen_cashea_file_id = None
regalos_hoy = []

ANIMALITOS_DICT = {
    "0": "Delfín",
    "00": "Ballena",
    "1": "Carnero",
    "2": "Toro",
    "3": "Ciempiés",
    "4": "Alacrán",
    "5": "León",
    "6": "Rana",
    "7": "Perico",
    "8": "Ratón",
    "9": "Águila",
    "10": "Tigre",
    "11": "Gato",
    "12": "Caballo",
    "13": "Mono",
    "14": "Paloma",
    "15": "Zorro",
    "16": "Oso",
    "17": "Pavo",
    "18": "Burro",
    "19": "Chivo",
    "20": "Cochino",
    "21": "Gallo",
    "22": "Camello",
    "23": "Cebra",
    "24": "Iguana",
    "25": "Gallina",
    "26": "Vaca",
    "27": "Perro",
    "28": "Samuro",
    "29": "Elefante",
    "30": "Caimán",
    "31": "Lapa",
    "32": "Ardilla",
    "33": "Pescado",
    "34": "Venado",
    "35": "Jirafa",
    "36": "Culebra",
}


def inicializar_db():
  """Inicializa la base de datos SQLite persistente para control de duplicados."""
  try:
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
            CREATE TABLE IF NOT EXISTS sent_results (
                result_id TEXT PRIMARY KEY,
                fecha TEXT,
                agencia TEXT,
                loteria TEXT,
                hora TEXT,
                resultado TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
    conn.commit()
    conn.close()
    logging.info("🗄️ Base de datos SQLite inicializada correctamente.")
  except Exception as e:
    logging.error(f"❌ Error inicializando base de datos SQLite: {e}")


def _normalizar_hora_clave(hora_str):
  """Normaliza la hora a formato estándar HH:MM AM/PM para que nunca varíe por espacios."""
  h_clean = re.sub(r"\s+", " ", limpiar_texto(str(hora_str)).upper())
  try:
    return datetime.strptime(h_clean, "%I:%M %p").strftime("%I:%M %p")
  except Exception:
    return h_clean


def verificar_y_registrar_resultado(
    fecha, agencia, loteria, hora, resultado
):
  """Función central atómica para evitar duplicados por FECHA + AGENCIA + LOTERIA + HORA."""
  f_norm = limpiar_texto(str(fecha)).upper()
  ag_norm = normalizar_nombre(str(agencia))
  lot_norm = normalizar_nombre(str(loteria))
  h_norm = _normalizar_hora_clave(hora)
  res_norm = limpiar_texto(str(resultado)).upper()

  result_id = f"{f_norm}_{ag_norm}_{lot_norm}_{h_norm}"

  try:
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute(
        """
            INSERT OR IGNORE INTO sent_results (result_id, fecha, agencia, loteria, hora, resultado)
            VALUES (?, ?, ?, ?, ?, ?)
        """,
        (result_id, f_norm, ag_norm, lot_norm, h_norm, res_norm),
    )
    conn.commit()

    if cursor.rowcount > 0:
      logging.info(
          f"[NEW RESULT] Resultado nuevo detectado: {lot_norm} | {h_norm} |"
          f" {res_norm}"
      )
      return True
    return False
  except Exception as e:
    logging.error(f"[RESULT ERROR] Error SQLite: {e}")
    return False
  finally:
    if "conn" in locals() and conn:
      conn.close()


def es_hora_actual_valida(hora_sorteo_str, tolerancia_minutos=40):
  """Solo publica sorteos recientes (máximo 40 min de diferencia) para evitar reenviar sorteos viejos."""
  try:
    ahora = datetime.now()
    hora_limpia = _normalizar_hora_clave(hora_sorteo_str)
    dt_sorteo = datetime.strptime(hora_limpia, "%I:%M %p").replace(
        year=ahora.year, month=ahora.month, day=ahora.day
    )
    diferencia_minutos = (ahora - dt_sorteo).total_seconds() / 60.0
    return -10 <= diferencia_minutos <= tolerancia_minutos
  except Exception:
    return False


def guardar_respaldo_en_telegram(clave, file_id):
  """Guarda los file_id en la nube de Telegram para que sobrevivan a los reinicios de Render."""
  for _ in range(2):
    try:
      url_get = f"{TG_API_BASE}/bot{TOKEN}/getMyCommands"
      resp = http_session.get(url_get, timeout=8).json()
      comandos_actuales = resp.get("result", [])

      nuevos_comandos = [
          c for c in comandos_actuales if not c["command"].startswith("img_")
      ]

      cashea_id = file_id if clave == "cashea" else imagen_cashea_file_id
      taquilla_id = file_id if clave == "taquilla" else imagen_taquilla_file_id

      if cashea_id:
        nuevos_comandos.append(
            {"command": "img_cashea", "description": cashea_id}
        )
      if taquilla_id:
        hoy_tag = datetime.now().strftime("%Y%m%d")
        nuevos_comandos.append({
            "command": "img_taquilla",
            "description": f"{hoy_tag}|{taquilla_id}",
        })

      url_set = f"{TG_API_BASE}/bot{TOKEN}/setMyCommands"
      r_set = http_session.post(
          url_set, json={"commands": nuevos_comandos}, timeout=8
      )
      if r_set.status_code == 200:
        logging.info(f"☁️ Respaldo en nube de Telegram actualizado: {clave}")
        return True
    except Exception:
      time.sleep(1)
  return False


def recuperar_respaldo_de_telegram():
  """Recupera automáticamente las fotos guardadas desde Telegram al iniciar Render."""
  global imagen_cashea_file_id, imagen_taquilla_file_id, taquilla_activa_hoy
  try:
    url_get = f"{TG_API_BASE}/bot{TOKEN}/getMyCommands"
    resp = http_session.get(url_get, timeout=8).json()
    if not resp.get("ok"):
      return
    comandos = resp.get("result", [])
    hoy_tag = datetime.now().strftime("%Y%m%d")

    for c in comandos:
      if c["command"] == "img_cashea" and c.get("description"):
        imagen_cashea_file_id = c["description"].strip()
        logging.info("☁️ Imagen de Cashea recuperada desde Telegram.")
      elif c["command"] == "img_taquilla" and c.get("description"):
        partes = c["description"].strip().split("|", 1)
        if len(partes) == 2 and partes[0] == hoy_tag:
          imagen_taquilla_file_id = partes[1]
          taquilla_activa_hoy = True
          logging.info("☁️ Imagen de Taquilla Activa recuperada desde Telegram.")
  except Exception as e:
    logging.warning(f"⚠️ Nota recuperando respaldo de Telegram: {e}")


def cargar_estado_disco():
  global primera_ejecucion, ultima_hora_polla, taquilla_activa_hoy, imagen_taquilla_file_id, imagen_cashea_file_id, regalos_hoy
  recuperar_respaldo_de_telegram()

  if os.path.exists(STATE_FILE):
    try:
      with open(STATE_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        saved_cashea = data.get("imagen_cashea", None)
        if saved_cashea and not imagen_cashea_file_id:
          imagen_cashea_file_id = saved_cashea

        hoy_str = datetime.now().strftime("%Y-%m-%d")
        if data.get("fecha") == hoy_str:
          primera_ejecucion = False
          if data.get("ultima_polla_hora"):
            h_data = data.get("ultima_polla_hora")
            ultima_hora_polla = (
                datetime.strptime(h_data[0], "%Y-%m-%d").date(),
                h_data[1],
            )
          if data.get("taquilla_activa"):
            taquilla_activa_hoy = True
          if data.get("imagen_taquilla"):
            imagen_taquilla_file_id = data.get("imagen_taquilla")
          regalos_hoy = data.get("regalos_hoy", [])
          return
    except Exception:
      pass
  primera_ejecucion = False
  ultima_hora_polla = None
  regalos_hoy = []


def guardar_estado_disco():
  try:
    hoy_str = datetime.now().strftime("%Y-%m-%d")
    polla_serializable = None
    if ultima_hora_polla:
      polla_serializable = [str(ultima_hora_polla[0]), ultima_hora_polla[1]]

    data = {
        "fecha": hoy_str,
        "primera_ejecucion": primera_ejecucion,
        "ultima_polla_hora": polla_serializable,
        "taquilla_activa": taquilla_activa_hoy,
        "imagen_taquilla": imagen_taquilla_file_id,
        "imagen_cashea": imagen_cashea_file_id,
        "regalos_hoy": regalos_hoy,
    }
    with open(STATE_FILE, "w", encoding="utf-8") as f:
      json.dump(data, f, ensure_ascii=False, indent=2)
  except Exception:
    pass


inicializar_db()
cargar_estado_disco()

caption_taquilla = (
    "✅ AGENCIA HAROLD JOSÉ ACTIVA ✅\n"
    "Ya estamos operativos brindando la mejor atención. Calidad, respaldo y"
    " rapidez en cada una de todas tus solicitudes.\n\n"
    "📲 Envía tus jugadas:\n"
    "(Comprobante de pago / Lotería / monto / Hora)\n\n"
    "📖 Consulta nuestro reglamento aquí:\n"
    "https://wa.me/p/33319103291071105/584124489363\n"
    "🚀 Agiliza tu proceso aquí:"
    " https://wa.me/p/24724650613899486/584124489363\n\n"
    "RESULTADOS AUTOMÁTICOS\n"
    f"{ENLACE_CANAL}\n\n"
    "¡Mucho éxito en la jornada de hoy! 🍀✨"
)

TEXTO_PUBLICITARIO = (
    "🔥 ¡NUEVO EN AGENCIA HAROLD JOSÉ! 🔥\n"
    "💥 ¡AHORA TENEMOS CACHÉA! 💥\n"
    "🎰 TODAS TUS LOTERÍAS EN UN SOLO LUGAR\n"
    "💰 Ruletas • Triples • Tripletas • Pollas\n"
    "🛡 6 AÑOS DE CONFIANZA EN TODA VENEZUELA\n"
    "💳 Pago Móvil y Transferencias\n"
    "🚀 Cupos altos para jugar en grande\n"
    "👇 REVISA TODO LO QUE TENEMOS DISPONIBLE 👇\n"
    "➖➖➖➖➖➖➖➖➖➖\n"
    "🎰 RULETAS DISPONIBLES 🎰\n"
    "• Calamar Millonario\n"
    "• Cazaloton\n"
    "• Centena Animalitos\n"
    "• Centena Plus\n"
    "• Cóndor Gana\n"
    "• Fruti Gana\n"
    "• Gatazo\n"
    "• Granja Millonaria\n"
    "• Granjazo\n"
    "• Granjita Plus\n"
    "• Guaca Activa 37\n"
    "• Guacharito Millonario\n"
    "• Guácharo Activo\n"
    "• La Granjita\n"
    "• La Ricachona\n"
    "• Loto Animalito\n"
    "• Loto Chaima\n"
    "• Lotto Activo\n"
    "• Lotto Gato\n"
    "• Lotto Inter\n"
    "• Lotto Max\n"
    "• Lotto Pantera\n"
    "• Lotto RD\n"
    "• Mega Animal\n"
    "• Mega Guaca\n"
    "• Monje Millonario\n"
    "• Ruleta Activa\n"
    "• Selva Plus\n"
    "• Tropi Gana\n"
    "➖➖➖➖➖➖➖➖➖➖\n"
    "🔢 TRIPLES Y TERMINALES 🔢\n"
    "• Trio Activo\n"
    "• Triple Fácil\n"
    "• Triple Chance\n"
    "• Triple Caliente\n"
    "• Triple Zulia\n"
    "• Triple Táchira\n"
    "• Triple Caracas\n"
    "• Triple Zamorano\n"
    "• Triple Gana\n"
    "• Triple Napa\n"
    "• Ricachona\n"
    "• Triple Centena\n"
    "• Triple Dorado\n"
    "• La Ruca\n"
    "➖➖➖➖➖➖➖➖➖➖\n"
    "🎰 TRIPLETAS DISPONIBLES 🎰\n"
    "⚠️ SÓLO SE SELLA HASTA LAS 8:50 AM\n"
    "🚫 NO VENDO BASES\n"
    "• Lotto Activo | La Granjita | Selva Plus\n"
    "• Guácharo Activo | Lotto Inter | Cazaloton\n"
    "• Guacharito Millonario | Monje Millonario | Tropi Gana | Cóndor Gana |"
    " Granja Millonaria | Fruti Gana | Granjazo | Lotto Max | Ruleta Activa |"
    " Guaca37....\n"
    "➖➖➖➖➖➖➖➖➖➖\n"
    "🎊 POLLAS Y DUPLETAS 🎊\n"
    "• Polla Animaniacs | Mini Polla\n"
    "• Pozo Millonario | Super Polla\n"
    "• Super Seven | Micro Polla\n"
    "• Sumatoria Niño de Oro\n"
    "• Polla por Puntos | Dupletas y más...\n"
    "➖➖➖➖➖➖➖➖➖➖\n"
    "📢 ÚNETE A NUESTRA COMUNIDAD OFICIAL 🎲🔥\n"
    "📲 Entra a nuestro canal de Telegram y consulta todos los resultados:\n"
    f"👉 {ENLACE_CANAL}\n"
    "🔥 AGENCIA HAROLD JOSÉ 🔥\n"
    "💰 JUEGA CON CONFIANZA"
)

TEXTO_CASHEA = (
    "✨ ¡Tu jugada favorita ahora con facilidades de pago! 💜🔥\n\n"
    "En la AGENCIA HAROLD JOSÉ te ayudamos a ganar: juega hoy, paga después con"
    " Cashea y llévate ese premio que tanto esperas. 💸\n\n"
    "📲 Activa tu jugada escribiendo al WhatsApp: 04124489363. ¡Atención rápida y"
    " segura! ⚡"
)

TEXTO_PROMO_PORTAL = (
    "🚀 *¡TODO EN UN SOLO LUGAR • AGENCIA HAROLD JOSÉ!* 🚀\n\n"
    "Entra ya a nuestro *Portal Oficial* y consulta al instante:\n"
    "✅ *Resultados en vivo* de todas las loterías\n"
    "🍀 *Datos gratis y Pirámide* del día\n"
    "🎟️ *Pollas del día* y *Sorteos especiales*\n\n"
    "👇 *Toca el botón para entrar ahora:*"
)

HEADER_RESULTADOS = (
    "AGENCIA HAROLD JOSÉ\n"
    "SEGURIDAD Y CONFIANZA\n"
    "RESULTADOS OFICIALES\n"
    "📲JUEGA AQUI👇👇\n"
    "WHATSAPP: 04124489363\n\n"
    f"📢 CANAL DE RESULTADOS:\n{ENLACE_CANAL}"
)

app = Flask("")


@app.after_request
def agregar_cors(response):
  response.headers["Access-Control-Allow-Origin"] = "*"
  response.headers["Access-Control-Allow-Headers"] = "Content-Type"
  response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
  return response


def probar_conexion_telegram():
  try:
    r = http_session.get(
        f"{TG_API_BASE}/bot{TOKEN}/getMe", timeout=6
    )
    if r.status_code == 200 and r.json().get("ok"):
      return "CONECTADO 🟢 (Vía Cloudflare Worker ultrarrápido)"
    return f"ERROR 🔴 (Código {r.status_code}: {r.text[:60]})"
  except Exception as e:
    return f"TIMEOUT 🔴 ({e})"


@app.route("/")
def home():
  estado_tag = (
      "ACTIVADA 🟢 (Trabajando hoy)"
      if taquilla_activa_hoy
      else "DESACTIVADA 🔴 (No laborando)"
  )
  cashea_tag = (
      "CONFIGURADA 🟢 (Guardada en nube Telegram)"
      if imagen_cashea_file_id
      else "SOLO TEXTO 🟡 (Sin imagen aún)"
  )
  tg_status = probar_conexion_telegram()

  return (
      f"¡El bot de resultados de la AGENCIA HAROLD JOSÉ está activo en el canal"
      f" oficial {CANAL}!<br><br>"
      f"<b>Conexión Render ↔ Telegram:</b> {tg_status}<br>"
      f"<b>Fuente Principal:</b> Winbig Directo ({URL_LOTERIA})<br>"
      f"<b>Estado del aviso de taquilla de hoy:</b> {estado_tag}<br>"
      f"<b>Estado de la imagen de Cashea:</b> {cashea_tag}<br><br>"
      "<b>Subir Imagen Directa:</b><br>"
      "<form action='/subir_imagen' method='post' enctype='multipart/form-data'>"
      "<select name='tipo'><option value='cashea'>Imagen Cashea (Permanente)</option>"
      "<option value='taquilla'>Imagen Taquilla Activa (Hoy + 3PM)</option></select> "
      "<input type='file' name='foto' accept='image/*' required> "
      "<button type='submit'>Guardar y Publicar</button></form><br>"
      "<b>Pizarra Consolidada (Minuto 10 y Minuto 50):</b><br>"
      "📋 <a href='/pizarra'><b>Ver / Copiar Pizarra Consolidada Actualizada (WhatsApp)</b></a><br>"
      "👉 <a href='/test/pizarra'>Publicar Pizarra Consolidada Ahora en Telegram</a><br>"
      "🔍 <a href='/debug_db'>Ver nombres y horas exactas en Base de Datos</a><br>"
      "🌐 <a href='/debug_web'><b>Diagnóstico Directo Winbig (Inspección Cruda)</b></a><br><br>"
      "<b>Enlaces de prueba rápida (Test instantáneo):</b><br>"
      "👉 <a href='/test/madrugada'>Probar Saludo de Madrugada (6:30 AM)</a><br>"
      "👉 <a href='/test/piramide'>Probar Pirámide Numérica con Sumas por Fila (6:31 AM)</a><br>"
      "👉 <a href='/test/regalos'>Probar Regalos de la Agencia (6:45 AM)</a><br>"
      "👉 <a href='/test/saludo'>Probar Saludo Matutino (7:00 AM)</a><br>"
      "👉 <a href='/test/portal'><b>Probar Promo Portal App Web (7:45am / 12:30pm / 5:30pm / 9:09pm)</b></a><br>"
      "👉 <a href='/test/publicidad'>Probar Aviso Publicitario (7am/3pm/6pm)</a><br>"
      "👉 <a href='/test/cashea'>Probar Aviso con Botones Cashea (9am a 4:30 pm)</a><br>"
      "👉 <a href='/test/tiempocumplido'>Probar Tiempo Cumplido (Minuto 55)</a><br>"
      "👉 <a href='/test/bcv'>Probar Tasa Oficial BCV</a><br>"
      "👉 <a href='/test/taquilla_manual'>Probar Envío Manual de Taquilla Activa</a><br>"
      "👉 <a href='/test/pollas'>Probar Aviso de Pollas (Minuto 10)</a><br>"
      "👉 <a href='/test/resultados'>Forzar Revisión de Resultados Individuales</a><br>"
      "👉 <a href='/test/cierre'>Probar Mensaje de Cierre (9:10 PM)</a>"
  )


def _limpiar_html_texto(html_fragmento):
  txt = re.sub(r"<script[\s\S]*?</script>", " ", html_fragmento, flags=re.IGNORECASE)
  txt = re.sub(r"<style[\s\S]*?</style>", " ", txt, flags=re.IGNORECASE)
  txt = re.sub(r"<br\s*/?>", " ", txt, flags=re.IGNORECASE)
  txt = re.sub(r"<[^>]+>", " ", txt)
  txt = txt.replace("&nbsp;", " ").replace("&amp;", "&")
  return re.sub(r"\s+", " ", txt).strip()


def _extraer_resultados_winbig_directo():
  """Lee directamente https://lotery.winbigvzla.com/resultados con cache-busting."""
  url_fresca = f"{URL_LOTERIA}?t={int(time.time() * 1000)}"
  headers_winbig = {
      "User-Agent": random.choice([
          "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
          "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36",
          "Mozilla/5.0 (iPhone; CPU iPhone OS 17_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.6 Mobile/15E148 Safari/604.1",
      ]),
      "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
      "Accept-Language": "es-VE,es;q=0.9,en;q=0.8",
      "Referer": "https://lotery.winbigvzla.com/",
      "Cache-Control": "no-cache, no-store, must-revalidate",
      "Pragma": "no-cache",
  }

  try:
    r = requests.get(url_fresca, headers=headers_winbig, timeout=15)
    if r.status_code != 200:
      logging.warning(f"⚠️ Winbig directo devolvió HTTP {r.status_code}")
      return r.status_code, []
    html = r.text
  except Exception as e:
    logging.warning(f"⚠️ Error conectando directo a Winbig: {e}")
    return 503, []

  loterias_encontradas = []
  for nombre_oficial, patrones in LOTERIAS_WINBIG:
    m_inicio = None
    for pat in patrones:
      regex_ini = re.compile(
          rf">\s*{re.escape(pat)}\s*<[\s\S]{{0,700}}?(?:SORTEOS\s+OFICIALES|\d+\s*/\s*\d+\s*SORTEOS)",
          re.IGNORECASE,
      )
      m_inicio = regex_ini.search(html)
      if m_inicio:
        break
    if not m_inicio:
      continue

    resto = html[m_inicio.end(): m_inicio.end() + 55000]
    m_fin = re.search(r"ESTAD[IÍ]STICAS|COMPARTIR|\bJAULAS\b", resto, re.IGNORECASE)
    cuerpo = resto[: m_fin.start()] if m_fin else resto[:40000]

    matches_hora = list(re.finditer(r"\b(\d{1,2}:\d{2}\s*(?:AM|PM))\b", cuerpo, re.IGNORECASE))
    sorteos = []
    horas_vistas = set()

    for idx, mh in enumerate(matches_hora):
      hora = re.sub(r"\s+", " ", mh.group(1).upper()).strip()
      if hora in horas_vistas:
        continue
      horas_vistas.add(hora)

      next_pos = matches_hora[idx + 1].start() if idx + 1 < len(matches_hora) else len(cuerpo)
      texto_despues = _limpiar_html_texto(cuerpo[mh.end(): next_pos])

      es_pendiente = bool(re.match(r"^PENDIENTE\b", texto_despues, re.IGNORECASE)) or (
          "PENDIENTE" in texto_despues.upper()
          and not re.search(r"\b(00|\d{1,3})\s*[-–]\s*[A-ZÁÉÍÓÚÑ]{2,}", texto_despues, re.IGNORECASE)
      )
      if es_pendiente:
        continue

      m_res = re.search(
          r"\b(00|\d{1,3})\s*[-–]\s*([A-ZÁÉÍÓÚÑ\s.]{2,28})",
          texto_despues,
          re.IGNORECASE,
      )
      if not m_res:
        continue

      numero = m_res.group(1).strip()
      animal = re.sub(r"\s+\d+.*$", "", m_res.group(2)).strip().upper()
      if numero and animal and animal != "PENDIENTE":
        sorteos.append({"hora": hora, "numero": numero, "animal": animal})

    if sorteos:
      loterias_encontradas.append({"nombre": nombre_oficial, "sorteos": sorteos})

  return 200, loterias_encontradas


def _consultar_worker_limpio():
  """Respaldo secundario: consulta el Cloudflare Worker."""
  for intento in range(2):
    try:
      r = http_session.get(f"{API_RESULTADOS_WORKER}/?t={int(time.time())}", timeout=12)
      if r.status_code == 200:
        return r.status_code, r.json()
      logging.warning(f"⚠️ Worker devolvió HTTP {r.status_code} (intento {intento+1}/2)")
    except Exception as e:
      logging.warning(f"⚠️ Error consultando Worker (intento {intento+1}/2): {e}")
    time.sleep(2)
  return 503, {}


@app.route("/push_resultados", methods=["POST", "OPTIONS"])
def push_resultados():
  """Puente directo desde la App Web del cliente/taquilla hacia el bot de Telegram."""
  if request.method == "OPTIONS":
    return jsonify({"ok": True})
  try:
    payload = request.get_json(silent=True) or {}
    loterias_list = payload.get("loterias", [])
    if not isinstance(loterias_list, list) or not loterias_list:
      return jsonify({"ok": False, "error": "Sin loterías"}), 400
    Thread(
        target=_procesar_lista_loterias_json,
        args=(loterias_list,),
        daemon=True,
    ).start()
    return jsonify({"ok": True, "recibidas": len(loterias_list)})
  except Exception as e:
    return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/debug_web")
def debug_web():
  """Inspección cruda del HTML de Winbig para ver su estructura real."""
  url_fresca = f"{URL_LOTERIA}?t={int(time.time() * 1000)}"
  headers_wb = {
      "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
      "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
      "Referer": "https://lotery.winbigvzla.com/",
      "Cache-Control": "no-cache",
  }
  try:
    r = requests.get(url_fresca, headers=headers_wb, timeout=15)
    html = r.text
    tiene_lotto = "LOTTO ACTIVO" in html.upper()
    tiene_1200 = "12:00" in html
    tiene_ballena = "BALLENA" in html.upper()
    apis = sorted(set(re.findall(r'["\'](/api/[^"\']+|https?://[^"\']*api[^"\']*)["\']', html, re.IGNORECASE)))
    idx = html.upper().find("LOTTO ACTIVO")
    muestra = html[max(0, idx - 100): idx + 1800] if idx != -1 else html[:2000]
    muestra_segura = muestra.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return (
        f"<h3>Inspección Winbig</h3>"
        f"<p><b>Status:</b> {r.status_code} | <b>Tamaño HTML:</b> {len(html)} bytes</p>"
        f"<p><b>Contiene LOTTO ACTIVO:</b> {tiene_lotto} | <b>Contiene 12:00:</b> {tiene_1200} | <b>Contiene BALLENA:</b> {tiene_ballena}</p>"
        f"<p><b>APIs detectadas en el HTML:</b> {apis[:15]}</p>"
        f"<pre style='background:#111;color:#0f0;padding:10px;overflow:auto;'>{muestra_segura}</pre>"
        "<a href='/'>Volver</a>"
    )
  except Exception as e:
    return f"Error: {e}"


@app.route("/debug_db")
def debug_db():
  hoy_str = datetime.now().strftime("%Y-%m-%d")
  try:
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT loteria, hora, resultado FROM sent_results WHERE fecha = ? ORDER BY loteria, hora",
        (hoy_str,),
    )
    filas = cursor.fetchall()
    conn.close()
    items = "".join(
        f"<li><b>{lot}</b> (<code>{_resolver_codigo_loteria(lot)}</code>) | {h} → {r} ({_formatear_celda_pizarra(_resolver_codigo_loteria(lot) or '', r)})</li>"
        for lot, h, r in filas
    )
    return f"<h3>Resultados guardados hoy ({hoy_str}):</h3><ul>{items}</ul><a href='/'>Volver</a>"
  except Exception as e:
    return f"Error: {e}"


@app.route("/subir_imagen", methods=["POST"])
def subir_imagen():
  global imagen_cashea_file_id, imagen_taquilla_file_id, taquilla_activa_hoy
  tipo = request.form.get("tipo")
  foto = request.files.get("foto")
  if not foto:
    return "No seleccionaste ninguna imagen.", 400

  try:
    url = f"{TG_API_BASE}/bot{TOKEN}/sendPhoto"
    caption_tmp = (
        caption_taquilla if tipo == "taquilla" else "Actualizando imagen Cashea..."
    )
    files = {"photo": (foto.filename, foto.read(), foto.content_type)}
    data = {"chat_id": CANAL, "caption": caption_tmp}

    resp = http_session.post(url, data=data, files=files, timeout=15).json()
    if not resp.get("ok"):
      return f"Error subiendo a Telegram: {resp}. <a href='/'>Volver</a>", 500

    file_id = resp["result"]["photo"][-1]["file_id"]
    msg_id = resp["result"]["message_id"]

    if tipo == "cashea":
      imagen_cashea_file_id = file_id
      guardar_estado_disco()
      guardar_respaldo_en_telegram("cashea", file_id)
      http_session.post(
          f"{TG_API_BASE}/bot{TOKEN}/deleteMessage",
          json={"chat_id": CANAL, "message_id": msg_id},
          timeout=8,
      )
      return "✅ ¡Imagen de Cashea guardada permanentemente en la nube! <a href='/'>Volver</a>"
    else:
      taquilla_activa_hoy = True
      imagen_taquilla_file_id = file_id
      guardar_estado_disco()
      guardar_respaldo_en_telegram("taquilla", file_id)
      return "✅ ¡Taquilla Activa publicada en el canal y programada para las 3:00 PM! <a href='/'>Volver</a>"
  except Exception as e:
    return f"❌ Error subiendo imagen: {e}. <a href='/'>Volver</a>", 504


def ejecutar_en_segundo_plano(func):
  Thread(target=func, daemon=True).start()
  return "✅ Orden enviada al bot (revisa tu canal de Telegram en 2 segundos). <a href='/'>Volver</a>"


@app.route("/test/madrugada")
def test_madrugada():
  return ejecutar_en_segundo_plano(enviar_saludo_madrugada)


@app.route("/test/piramide")
def test_piramide():
  return ejecutar_en_segundo_plano(enviar_piramide_diaria)


@app.route("/test/regalos")
def test_regalos():
  return ejecutar_en_segundo_plano(enviar_regalos_agencia)


@app.route("/test/saludo")
def test_saludo():
  return ejecutar_en_segundo_plano(enviar_saludo_matutino)


@app.route("/test/portal")
def test_portal():
  return ejecutar_en_segundo_plano(enviar_anuncio_portal_app)


@app.route("/test/publicidad")
def test_publicidad():
  return ejecutar_en_segundo_plano(enviar_anuncio_publicitario)


@app.route("/test/cashea")
def test_cashea():
  return ejecutar_en_segundo_plano(enviar_anuncio_cashea)


@app.route("/test/tiempocumplido")
def test_tiempocumplido():
  return ejecutar_en_segundo_plano(enviar_aviso_tiempo_cumplido)


@app.route("/test/bcv")
def test_bcv():
  return ejecutar_en_segundo_plano(enviar_tasa_dolar)


@app.route("/test/taquilla_manual")
def test_taquilla_manual():
  def _run():
    global taquilla_activa_hoy, imagen_taquilla_file_id
    taquilla_activa_hoy = True
    guardar_estado_disco()
    if imagen_taquilla_file_id:
      enviar_telegram_foto(imagen_taquilla_file_id, caption_taquilla)
    else:
      enviar_telegram(caption_taquilla, disable_web_preview=True)

  return ejecutar_en_segundo_plano(_run)


@app.route("/test/pollas")
def test_pollas():
  return ejecutar_en_segundo_plano(tarea_minuto_diez)


@app.route("/test/resultados")
def test_resultados():
  return ejecutar_en_segundo_plano(verificar_resultados)


@app.route("/test/cierre")
def test_cierre():
  return ejecutar_en_segundo_plano(enviar_mensaje_cierre)


@app.route("/test/pizarra")
def test_pizarra():
  return ejecutar_en_segundo_plano(publicar_pizarra_consolidada)


@app.route("/pizarra")
def ver_pizarra_web():
  texto = generar_pizarra_consolidada()
  return (
      "<html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>"
      "<title>Pizarra Consolidada - Agencia Harold José</title></head>"
      "<body style='font-family:sans-serif;max-width:520px;margin:20px auto;padding:10px;'>"
      "<h3>📋 Pizarra Consolidada Actualizada</h3>"
      "<button onclick='copiar()' style='padding:12px 18px;font-size:16px;background:#25D366;color:#fff;border:none;border-radius:8px;cursor:pointer;width:100%;margin-bottom:12px;'>"
      "📋 COPIAR TABLA PARA WHATSAPP</button>"
      "<textarea id='tabla' rows='32' style='width:100%;font-family:monospace;font-size:14px;padding:10px;'>"
      f"{texto}</textarea><br><br>"
      "<a href='/'>⬅️ Volver al Panel Principal</a>"
      "<script>function copiar(){var t=document.getElementById('tabla');t.select();t.setSelectionRange(0,99999);navigator.clipboard.writeText(t.value);alert('✅ ¡Pizarra copiada! Ya puedes pegarla en WhatsApp.');}</script>"
      "</body></html>"
  )


def limpiar_texto(texto):
  return " ".join(texto.split())


def normalizar_nombre(texto):
  return re.sub(r"[^A-Z0-9]", "", texto.upper())


def enviar_telegram(mensaje, disable_web_preview=True):
  url = f"{TG_API_BASE}/bot{TOKEN}/sendMessage"
  payload = {
      "chat_id": CANAL,
      "text": mensaje,
      "parse_mode": "Markdown",
      "disable_web_page_preview": disable_web_preview,
  }
  for intento in range(1, 3):
    try:
      response = http_session.post(url, json=payload, timeout=10)
      if response.status_code == 200:
        logging.info("✅ Mensaje enviado correctamente al canal.")
        return True
      logging.warning(
          f"⚠️ Error al enviar al canal (intento {intento}/2): {response.text}"
      )
    except Exception as e:
      logging.warning(
          f"⚠️ Excepción de conexión con Telegram (intento {intento}/2): {e}"
      )
    time.sleep(1)
  return False


def enviar_telegram_texto_plano(mensaje, disable_web_preview=True):
  """Envía texto sin parse_mode y divide automáticamente si excede el límite de 4096 caracteres."""
  url = f"{TG_API_BASE}/bot{TOKEN}/sendMessage"
  separador = "❄️🍬❄️🍬❄️🍬❄️🍬❄️🍬❄️"
  partes = []

  if len(mensaje) <= 3850:
    partes = [mensaje]
  else:
    bloques = mensaje.split(f"\n{separador}\n")
    actual = ""
    for b in bloques:
      candidato = f"{actual}\n{separador}\n{b}" if actual else b
      if len(candidato) <= 3850:
        actual = candidato
      else:
        if actual:
          partes.append(actual)
        actual = b
    if actual:
      partes.append(actual)

  exito_total = True
  for idx, parte in enumerate(partes, 1):
    payload = {
        "chat_id": CANAL,
        "text": parte,
        "disable_web_page_preview": disable_web_preview,
    }
    enviado_parte = False
    for intento in range(1, 4):
      try:
        response = http_session.post(url, json=payload, timeout=12)
        if response.status_code == 200:
          logging.info(
              f"✅ Pizarra consolidada enviada ({idx}/{len(partes)})"
              " correctamente."
          )
          enviado_parte = True
          break
        logging.warning(
            f"⚠️ Error al enviar pizarra parte {idx} (intento {intento}/3):"
            f" {response.text}"
        )
      except Exception as e:
        logging.warning(
            f"⚠️ Excepción al enviar pizarra parte {idx} (intento {intento}/3):"
            f" {e}"
        )
      time.sleep(1.5)
    if not enviado_parte:
      exito_total = False
    if idx < len(partes):
      time.sleep(1)
  return exito_total


def enviar_telegram_con_botones(mensaje, reply_markup_dict):
  url = f"{TG_API_BASE}/bot{TOKEN}/sendMessage"
  payload = {
      "chat_id": CANAL,
      "text": mensaje,
      "parse_mode": "Markdown",
      "reply_markup": reply_markup_dict,
      "disable_web_page_preview": True,
  }
  for intento in range(1, 3):
    try:
      response = http_session.post(url, json=payload, timeout=10)
      if response.status_code == 200:
        return True
      logging.warning(
          f"⚠️ Error al enviar mensaje con botones (intento {intento}/2):"
          f" {response.text}"
      )
    except Exception as e:
      logging.warning(
          f"⚠️ Excepción al enviar mensaje con botones (intento {intento}/2): {e}"
      )
    time.sleep(1)
  return False


def enviar_telegram_foto(photo_id, caption):
  url = f"{TG_API_BASE}/bot{TOKEN}/sendPhoto"
  payload = {
      "chat_id": CANAL,
      "photo": photo_id,
      "caption": caption,
      "parse_mode": "Markdown",
  }
  for intento in range(1, 3):
    try:
      response = http_session.post(url, json=payload, timeout=12)
      if response.status_code == 200:
        return True
      logging.warning(
          f"⚠️ Error al enviar foto al canal (intento {intento}/2):"
          f" {response.text}"
      )
    except Exception as e:
      logging.warning(
          f"⚠️ Excepción al enviar foto (intento {intento}/2): {e}"
      )
    time.sleep(1)
  return False


def enviar_telegram_foto_con_botones(photo_id, caption, reply_markup_dict=None):
  url = f"{TG_API_BASE}/bot{TOKEN}/sendPhoto"
  payload = {
      "chat_id": CANAL,
      "photo": photo_id,
      "caption": caption,
      "parse_mode": "Markdown",
  }
  if reply_markup_dict:
    payload["reply_markup"] = reply_markup_dict
  for intento in range(1, 3):
    try:
      response = http_session.post(url, json=payload, timeout=12)
      if response.status_code == 200:
        return True
      logging.warning(
          f"⚠️ Error al enviar foto con botones (intento {intento}/2):"
          f" {response.text}"
      )
    except Exception as e:
      logging.warning(
          f"⚠️ Excepción al enviar foto con botones (intento {intento}/2): {e}"
      )
    time.sleep(1)
  return False


def limpiar_memoria_diaria():
  global primera_ejecucion, taquilla_activa_hoy, imagen_taquilla_file_id, ultima_hora_polla, regalos_hoy
  primera_ejecucion = False
  taquilla_activa_hoy = False
  imagen_taquilla_file_id = None
  ultima_hora_polla = None
  regalos_hoy = []
  guardar_estado_disco()
  guardar_respaldo_en_telegram("cashea", imagen_cashea_file_id)
  logging.info(
      "🧹 Memoria diaria limpiada. La imagen de Cashea se mantiene en la nube."
  )


def enviar_saludo_madrugada():
  enviar_telegram(
      "🎯 AGENCIA HAROLD JOSÉ 🎯\n\n🌅 ¡Despertando con la mejor energía y"
      " listos para ganar! 🌅\n\nComenzamos este nuevo día activos y"
      " enfocados. ¡Que la suerte esté de nuestro lado! 🍀🔥",
      disable_web_preview=True,
  )


def generar_piramide():
  ahora = datetime.now()
  fecha_str = ahora.strftime("%d/%m/%Y")
  digitos = [int(c) for c in fecha_str if c.isdigit()]
  filas = [digitos]
  while len(filas[-1]) > 1:
    actual = filas[-1]
    siguiente = [(actual[i] + actual[i + 1]) % 10 for i in range(len(actual) - 1)]
    filas.append(siguiente)

  lineas_formateadas = []
  sumas_filas_texto = []
  sufijos_filas = ["1RA", "2DA", "3RA", "4TA", "5TA", "6RA", "7RA", "8RA"]

  for i, f in enumerate(filas):
    nums_str = "  ".join(str(d) for d in f)
    dots_count = 3 + (i * 2)
    lineas_formateadas.append(f"{'.' * dots_count}  {nums_str}  {'.' * dots_count}")

    suma_fila = sum(f)
    nombre_fila = sufijos_filas[i] if i < len(sufijos_filas) else f"{i+1}TA"
    sumas_filas_texto.append(f"• {nombre_fila} FILA: {suma_fila}")

  cuerpo_piramide = "\n".join(lineas_formateadas)
  bloque_sumas = "\n".join(sumas_filas_texto)

  seed_val = (
      int(ahora.strftime("%Y%m%d"))
      + ahora.hour * 100
      + ahora.minute
      + random.randint(100, 999)
  )
  rnd = random.Random(seed_val)

  candidates = []
  for f in filas:
    for idx in range(len(f) - 1):
      val = (f[idx] * 10 + f[idx + 1] + rnd.randint(1, 15)) % 37
      candidates.append(f"{val:02d}" if val != 0 else "0")
      candidates.append("00")
    for num in f:
      val = (num * 7 + rnd.randint(1, 15)) % 37
      candidates.append(f"{val:02d}" if val != 0 else "0")
      candidates.append("00")

  unique_candidates = []
  for c in candidates:
    if c not in unique_candidates:
      unique_candidates.append(c)

  rnd.shuffle(unique_candidates)

  while len(unique_candidates) < 6:
    r_val = rnd.randint(0, 36)
    c_rand = (
        f"{r_val:02d}" if r_val != 0 else ("0" if rnd.random() > 0.5 else "00")
    )
    if c_rand not in unique_candidates:
      unique_candidates.append(c_rand)

  d1 = f"{unique_candidates[0]}-{unique_candidates[1]}-{unique_candidates[2]}"
  d2 = f"{unique_candidates[3]}-{unique_candidates[4]}-{unique_candidates[5]}"

  return (
      "🎯 AGENCIA HAROLD JOSÉ 🎯\n📢 REPORTE TÁCTICO - LA PIRÁMIDE 📢\n\n"
      f"📅 Fecha: {fecha_str}\nAnálisis matemático actualizado y listo para"
      f" la jugada. ¡A asegurar posición:\n\n{cuerpo_piramide}\n\n📊 SUMA POR"
      f" FILA:\n{bloque_sumas}\n\n🔥 DATOS CLAVES PARA HOY:\n📌"
      f" {d1}\n📌 {d2}\n\n⚡ ¡La precisión y los números hablan por sí"
      " solos! ¡Juega con confianza y gana con nosotros! 🍀 💰"
  )


def enviar_piramide_diaria():
  enviar_telegram(generar_piramide(), disable_web_preview=True)


def generar_regalos_agencia():
  global regalos_hoy
  ahora = datetime.now()
  fecha_str = ahora.strftime("%d/%m/%Y")
  seed_val = int(ahora.strftime("%Y%m%d"))
  rnd = random.Random(seed_val)

  nums_disponibles = list(range(37))
  rnd.shuffle(nums_disponibles)

  regalos_hoy = []
  seleccionados = nums_disponibles[:3]
  for num in seleccionados:
    num_str = (
        f"{num:02d}" if num != 0 else ("0" if rnd.random() > 0.5 else "00")
    )
    if num == 0:
      num_str = "0"
    animal = ANIMALITOS_DICT.get(
        num_str, ANIMALITOS_DICT.get(str(num), "Animal")
    )
    regalos_hoy.append((num_str, animal))

  guardar_estado_disco()

  r1 = f"{regalos_hoy[0][0]} - {regalos_hoy[0][1]}"
  r2 = f"{regalos_hoy[1][0]} - {regalos_hoy[1][1]}"
  r3 = f"{regalos_hoy[2][0]} - {regalos_hoy[2][1]}"

  return (
      "🎁 LOS REGALOS DE LA AGENCIA HAROLD JOSÉ 🎁\n"
      f"📅 Fecha: {fecha_str}\n\n¡Los fijos recomendados para reventar la"
      f" banca hoy:\n\n⭐ 1er Regalo: {r1}\n⭐ 2do Regalo: {r2}\n⭐ 3er Regalo:"
      f" {r3}\n\n📲 WHATSAPP: 04124489363\n{ENLACE_CANAL}\n\n¡Mucha suerte en"
      " sus jugadas! 🍀✨"
  )


def enviar_regalos_agencia():
  enviar_telegram(generar_regalos_agencia(), disable_web_preview=True)


def enviar_saludo_matutino():
  enviar_telegram(
      "🎯 AGENCIA HAROLD JOSÉ 🎯\n\n🌅 ¡Buenos días a todos! 🌅\n\nYa arrancamos"
      " un nuevo día con la mejor energía. Estaremos compartiendo todos los"
      " resultados de los animalitos a medida que vayan saliendo.\n\n📢 Nuestros"
      " canales oficiales:\n🎟️ Catálogo y WhatsApp:"
      " https://wa.me/c/584124489363\n📸 Instagram:"
      " https://www.instagram.com/agenciaharoldjose (@agenciaharoldjose)\n📘"
      " Facebook: https://www.facebook.com/agharoldjosee\n💬 Canal de WhatsApp:"
      " https://whatsapp.com/channel/0029Vaza7YIGzzKJq7as7s1T\n\n¡Mucha suerte"
      " en sus jugadas el día de hoy y a ganar! 🍀🔥",
      disable_web_preview=True,
  )


def enviar_anuncio_portal_app():
  markup = InlineKeyboardMarkup()
  markup.add(
      InlineKeyboardButton(
          "🌐 ENTRAR AL PORTAL • RESULTADOS Y DATOS", url=ENLACE_PORTAL_APP
      )
  )
  enviar_telegram_con_botones(TEXTO_PROMO_PORTAL, markup.to_dict())


def enviar_anuncio_publicitario():
  enviar_telegram(TEXTO_PUBLICITARIO, disable_web_preview=True)


def enviar_anuncio_cashea():
  global imagen_cashea_file_id
  if not imagen_cashea_file_id:
    recuperar_respaldo_de_telegram()

  markup = InlineKeyboardMarkup()
  url_jugar = "https://wa.me/584124489363?text=Hola%2C%20quiero%20jugar%20con%20Cashea%20en%20Agencia%20Harold%20Jos%C3%A9."
  url_consultar = "https://wa.me/584124489363?text=Hola%2C%20quiero%20consultar%20mis%20cuotas%20de%20Cashea%20en%20Agencia%20Harold%20Jos%C3%A9."

  markup.add(
      InlineKeyboardButton("🎯 JUGAR CON CASHEA", url=url_jugar),
      InlineKeyboardButton("💳 CONSULTAR CASHEA", url=url_consultar),
  )
  markup_dict = markup.to_dict()

  if imagen_cashea_file_id:
    enviar_telegram_foto_con_botones(
        imagen_cashea_file_id, TEXTO_CASHEA, markup_dict
    )
  else:
    enviar_telegram_con_botones(TEXTO_CASHEA, markup_dict)


def enviar_aviso_tiempo_cumplido():
  enviar_telegram(
      "⏰ ¡Tiempo cumplido! Han finalizado las jugadas para este sorteo en la"
      " AGENCIA HAROLD JOSÉ. ¡Muy atentos a los resultados y que la suerte esté"
      " de tu lado! 🍀✨",
      disable_web_preview=True,
  )


def enviar_tasa_dolar():
  try:
    response = http_session.get(URL_BCV, timeout=10, verify=False)
    precio_dolar = "756,71"
    if response.status_code == 200:
      soup = BeautifulSoup(response.text, "html.parser")
      dolar_div = soup.find("div", id="dolar")
      if dolar_div and dolar_div.find("strong"):
        raw_precio = dolar_div.find("strong").get_text(strip=True)
        cleaned = re.sub(r"[^\d,\.]", "", raw_precio)
        cleaned = cleaned.replace(".", ",")
        parts = cleaned.split(",")
        if len(parts) >= 2:
          integers = parts[0]
          decimals = parts[1][:2]
          precio_dolar = f"{integers},{decimals}"
        elif len(parts) == 1 and parts[0]:
          precio_dolar = parts[0]

    enviar_telegram(
        "💵 TASA OFICIAL BCV 💵\n\n🏦 Moneda: Dólar Estadounidense\n📈 Precio"
        f" Oficial: Bs. {precio_dolar}\n\n🔗 Fuente: Banco Central de"
        " Venezuela",
        disable_web_preview=True,
    )
  except Exception as e:
    logging.error(f"Error BCV: {e}")


def tarea_envio_programado_taquilla():
  global taquilla_activa_hoy, imagen_taquilla_file_id
  if not taquilla_activa_hoy:
    recuperar_respaldo_de_telegram()

  if taquilla_activa_hoy:
    if imagen_taquilla_file_id:
      enviar_telegram_foto(imagen_taquilla_file_id, caption_taquilla)
      logging.info("✅ Taquilla activa reenviada automáticamente a las 3:00 PM.")
    else:
      enviar_telegram(caption_taquilla, disable_web_preview=True)
      logging.info("✅ Taquilla activa reenviada por texto a las 3:00 PM.")
  else:
    logging.info(
        "ℹ️ A las 3:00 PM la taquilla no fue activada en la mañana, se omite el"
        " envío."
    )


def tarea_minuto_diez():
  global ultima_hora_polla
  ahora = datetime.now()
  if (
      (ahora.hour == 7 and ahora.minute >= 10)
      or (7 < ahora.hour < 17)
      or (ahora.hour == 17 and ahora.minute == 0)
  ):
    clave_hora = (ahora.date(), ahora.hour)
    if ultima_hora_polla != clave_hora:
      ultima_hora_polla = clave_hora
      guardar_estado_disco()
      enviar_telegram(
          "🎯 AGENCIA HAROLD JOSÉ 🎯\n\n📢 ¡Pollas actualizadas!\nPuedes verlas"
          f" aquí 👇🏻\n{ENLACE_POLLAS}\n\n¡Mucho éxito! 🍀",
          disable_web_preview=False,
      )


def enviar_mensaje_cierre():
  global taquilla_activa_hoy, imagen_taquilla_file_id, ultima_hora_polla, regalos_hoy
  enviar_telegram(
      "🎯 AGENCIA HAROLD JOSÉ 🎯\n\n🌙 ¡FINAL DE JORNADA! 🌙\n\nEstos fueron"
      " todos los resultados del día de hoy. ¡Gracias por jugar con nosotros!"
      " Los esperamos el día de mañana con mucha más suerte y energía. 🍀✨",
      disable_web_preview=True,
  )
  taquilla_activa_hoy = False
  imagen_taquilla_file_id = None
  ultima_hora_polla = None
  regalos_hoy = []
  guardar_estado_disco()


# ==============================================================================
# MÓDULO INDEPENDIENTE: PIZARRA CONSOLIDADA AUTOMÁTICA (MINUTO 10 Y MINUTO 50)
# ==============================================================================

EMOJIS_ANIMAL_POR_NOMBRE = [
    ("PAVOREAL", "🦚"),
    ("COCODRILO", "🐊"),
    ("HIPOPOTAMO", "🦛"),
    ("ORNITORRINCO", "🦆"),
    ("MURCIELAGO", "🦇"),
    ("SALAMANDRA", "🦎"),
    ("SALTAMONTES", "🦗"),
    ("GUACAMAYA", "🦜"),
    ("AVESTRUZ", "🦤"),
    ("FLAMENCO", "🦩"),
    ("FLAMINGO", "🦩"),
    ("COROCORO", "🦩"),
    ("PELICANO", "🦤"),
    ("PINGUINO", "🐧"),
    ("MARIPOSA", "🦋"),
    ("MARIQUITA", "🐞"),
    ("ESCARABAJO", "🪲"),
    ("ESCORPION", "🦂"),
    ("TARANTULA", "🕷️"),
    ("PEREZOSO", "🦥"),
    ("PEREZOSA", "🦥"),
    ("CANGREJO", "🦀"),
    ("CANGREGO", "🦀"),
    ("LANGOSTINO", "🍤"),
    ("LANGOSTA", "🦞"),
    ("CAMARON", "🍤"),
    ("CALAMAR", "🦑"),
    ("MEDUSA", "🪼"),
    ("TIBURON", "🦈"),
    ("BALLENA", "🐋"),
    ("DELFIN", "🐬"),
    ("CARACOL", "🐌"),
    ("HORMIGA", "🐜"),
    ("ARDILLA", "🐿️"),
    ("MAPACHE", "🦝"),
    ("ZORRILLO", "🦨"),
    ("CASTOR", "🦫"),
    ("NUTRIA", "🦦"),
    ("CANGURO", "🦘"),
    ("BISONTE", "🦬"),
    ("BUFALO", "🦬"),
    ("ELEFANTE", "🐘"),
    ("RINOCERONTE", "🦏"),
    ("CAMELLO", "🐫"),
    ("DROMEDARIO", "🐪"),
    ("JIRAFA", "🦒"),
    ("VENADO", "🦌"),
    ("CIERVO", "🦌"),
    ("ALCE", "🫎"),
    ("RENO", "🦌"),
    ("CARNERO", "🐏"),
    ("OVEJA", "🐑"),
    ("CHIVO", "🐐"),
    ("CABRA", "🐐"),
    ("TORONJA", "💮"),
    ("TORO", "🐂"),
    ("VACA", "🐮"),
    ("BUEY", "🐂"),
    ("CABALLO", "🐎"),
    ("YEGUA", "🐎"),
    ("BURRO", "🫏"),
    ("MULA", "🫏"),
    ("COCHINO", "🐷"),
    ("CERDO", "🐷"),
    ("JABALI", "🐗"),
    ("PERRO", "🐶"),
    ("GATO", "🐱"),
    ("RATON", "🐭"),
    ("RATA", "🐀"),
    ("HAMSTER", "🐹"),
    ("CONEJO", "🐰"),
    ("LIEBRE", "🐇"),
    ("ERIZO", "🦔"),
    ("KOALA", "🐨"),
    ("PANDA", "🐼"),
    ("OSO", "🐻"),
    ("ZORRO", "🦊"),
    ("LOBO", "🐺"),
    ("CAMALEON", "🦎"),
    ("LEON", "🦁"),
    ("TIGRE", "🐯"),
    ("JAGUAR", "🐆"),
    ("LEOPARDO", "🐆"),
    ("PANTERA", "🐆"),
    ("GORILA", "🦍"),
    ("ORANGUTAN", "🦧"),
    ("MONO", "🐵"),
    ("CHIMPANCE", "🐒"),
    ("PERICO", "🦜"),
    ("LORO", "🦜"),
    ("TUCAN", "🦜"),
    ("AGUILA", "🦅"),
    ("GAVILAN", "🦅"),
    ("HALCON", "🦅"),
    ("BUITRE", "🦅"),
    ("SAMURO", "🦤"),
    ("ZAMURO", "🦤"),
    ("BUHO", "🦉"),
    ("LECHUZA", "🦉"),
    ("PALOMA", "🕊️"),
    ("GAVIOTA", "🕊️"),
    ("CISNE", "🦢"),
    ("GARZA", "🦩"),
    ("PATO", "🦆"),
    ("GANSO", "🪿"),
    ("GALLINA", "🐔"),
    ("GALLO", "🐓"),
    ("POLLITO", "🐤"),
    ("PAVO", "🦃"),
    ("ARANA", "🕷️"),
    ("RANA", "🐸"),
    ("SAPO", "🐸"),
    ("TORTUGA", "🐢"),
    ("CAIMAN", "🐊"),
    ("IGUANA", "🦎"),
    ("LAGARTO", "🦎"),
    ("DRAGON", "🐉"),
    ("CULEBRA", "🐍"),
    ("SERPIENTE", "🐍"),
    ("VIBORA", "🐍"),
    ("PESCADO", "🐠"),
    ("PEZ", "🐠"),
    ("PULPO", "🐙"),
    ("FOCA", "🦭"),
    ("MORSA", "🦭"),
    ("ORCA", "🐋"),
    ("ALACRAN", "🦂"),
    ("CIEMPIES", "🐛"),
    ("GUSANO", "🪱"),
    ("ORUGA", "🐛"),
    ("AVISPA", "🐝"),
    ("ABEJA", "🐝"),
    ("GRILLO", "🦗"),
    ("MOSCA", "🪰"),
    ("MOSQUITO", "🦟"),
    ("CUCARACHA", "🪳"),
    ("COMODIN", "🎰"),
    ("CEBRA", "🦓"),
    ("ZEBRA", "🦓"),
    ("GRANADA", "🍎"),
    ("MANZANA", "🍎"),
    ("CIRUELA", "🫐"),
    ("ARANDANO", "🫐"),
    ("NUEZ", "🌰"),
    ("CASTANA", "🌰"),
    ("DURAZNO", "🍑"),
    ("MELOCOTON", "🍑"),
    ("BANANA", "🍌"),
    ("CAMBUR", "🍌"),
    ("PLATANO", "🍌"),
    ("PINO", "🍍"),
    ("PINA", "🍍"),
    ("PERA", "🍐"),
    ("FRESA", "🍓"),
    ("SANDIA", "🍉"),
    ("PATILLA", "🍉"),
    ("MELON", "🍈"),
    ("UVA", "🍇"),
    ("NARANJA", "🍊"),
    ("MANDARINA", "🍊"),
    ("LIMON", "🍋"),
    ("COCO", "🥥"),
    ("CEREZA", "🍒"),
    ("MANGO", "🥭"),
    ("KIWI", "🥝"),
    ("AGUACATE", "🥑"),
    ("TOMATE", "🍅"),
    ("BERENJENA", "🍆"),
    ("MAIZ", "🌽"),
    ("ZANAHORIA", "🥕"),
    ("PIMENTON", "🫑"),
    ("AJI", "🌶️"),
    ("BROCOLI", "🥦"),
    ("CEBOLLA", "🧅"),
    ("AJO", "🧄"),
    ("PAPA", "🥔"),
    ("HONGO", "🍄"),
    ("MANI", "🥜"),
]

ALIAS_LOTERIAS_PIZARRA = {
    "LOTTOACTIVO": "L.ACT",
    "LOTOACTIVO": "L.ACT",
    "LACT": "L.ACT",
    "LAGRANJITA": "GRAJ",
    "GRANJITA": "GRAJ",
    "GRAJ": "GRAJ",
    "RULETAACTIVA": "R.ATC",
    "RATC": "R.ATC",
    "GUACHAROACTIVO": "G.ARO",
    "GARO": "G.ARO",
    "LOTTOCHAIMA": "CHAIM",
    "LOTOCHAIMA": "CHAIM",
    "ELCHAIMA": "CHAIM",
    "CHAIMA": "CHAIM",
    "CHAIM": "CHAIM",
    "MONJEMILLONARIO": "MONJE",
    "ELMONJEMILLONARIO": "MONJE",
    "LOTOMONJE": "MONJE",
    "LOTTOMONJE": "MONJE",
    "ELMONJE": "MONJE",
    "MONJE": "MONJE",
    "CALAMARMILLONARIAA": "CA-A",
    "CALAMARMILLONARIOA": "CA-A",
    "CAZALOTONA": "CA-A",
    "CALAMARA": "CA-A",
    "CAA": "CA-A",
    "CALAMARMILLONARIAB": "CA-B",
    "CALAMARMILLONARIOB": "CA-B",
    "CAZALOTONB": "CA-B",
    "CALAMARB": "CA-B",
    "CAB": "CA-B",
    "LOTOANIMALITO": "L.ANIM",
    "LOTTOANIMALITOS": "L.ANIM",
    "LOTTOANIMALITO": "L.ANIM",
    "LANIM": "L.ANIM",
    "LOTTOPANTERA": "L.PANT",
    "LAPANTERA": "L.PANT",
    "LPANT": "L.PANT",
    "CENTENAANIMAL": "CEN.A",
    "CENTENAANIMALITOS": "CEN.A",
    "CENTAUROACTIVO": "CEN.A",
    "CENA": "CEN.A",
    "LOTTOREAL": "L.REAL",
    "LREAL": "L.REAL",
    "LOTTOMAX": "L.MAX",
    "LMAX": "L.MAX",
    "GRANJAMILLONARIA": "G.MIL",
    "GUACHARITOMILLONARIO": "G.MIL",
    "GMIL": "G.MIL",
    "CONDORGANA": "COND",
    "COND": "COND",
    "FRUITAGANA": "FRUI",
    "FRUTIGANA": "FRUI",
    "FRUITY": "FRUI",
    "FRUI": "FRUI",
    "TROPIGANA": "TROP",
    "TROPICOGANA": "TROP",
    "TROP": "TROP",
    "GRANJITAPLUS": "G.PLUS",
    "GRANJAPLUS": "G.PLUS",
    "LAGRANJITAPLUS": "G.PLUS",
    "GPLUS": "G.PLUS",
    "CENTENAPLUS": "C.PLUS",
    "CAZALOTONPLUS": "C.PLUS",
    "CHANCEPLUS": "C.PLUS",
    "CPLUS": "C.PLUS",
    "SELVAPLUS": "SELV",
    "SELV": "SELV",
    "ELGUACHARITOMILLONARIO": "G.ITO",
    "GUACHARITO": "G.ITO",
    "GITO": "G.ITO",
    "LOTTOACTIVORDINT": "L.INT",
    "LOTTOACTIVORDINTERNACIONAL": "L.INT",
    "LOTTOINTER": "L.INT",
    "LOTTOINTERNACIONAL": "L.INT",
    "LINT": "L.INT",
    "GRANJAZO": "G.AZO",
    "GATAZO": "G.AZO",
    "GAZO": "G.AZO",
    "MEGAGUACA": "M.GUACA",
    "MEGAGUACHARO": "M.GUACA",
    "MGUACA": "M.GUACA",
    "GUACAACTIVA": "GUACA",
    "GUACAACTIVA37": "GUACA",
    "GUACA37": "GUACA",
    "GUACA": "GUACA",
    "GUACHARO": "GUACA",
    "MEGAANIMAL": "MG.A",
    "MGA": "MG.A",
    "CHANCEANIMAL": "CHN.A",
    "CHANCEANIMALITOS": "CHN.A",
    "CHNA": "CHN.A",
    "LOTTOACTIVORDOMINICANA": "L.RD",
    "LOTOACTIVORDOMINICANA": "L.RD",
    "LOTTOACTIVOREPUBLICADOMINICANA": "L.RD",
    "LOTTOACTIVODOMINICANA": "L.RD",
    "LRD": "L.RD",
}

OFFSET_MINUTOS_PIZARRA = {
    "MONJE": 5,
    "G.PLUS": -5,
}


def _resolver_codigo_loteria(lot_db):
  if lot_db in ALIAS_LOTERIAS_PIZARRA:
    return ALIAS_LOTERIAS_PIZARRA[lot_db]
  if "GRANJ" in lot_db and "PLUS" in lot_db:
    return "G.PLUS"
  if "MONJE" in lot_db:
    return "MONJE"
  if "CHAIMA" in lot_db:
    return "CHAIM"
  if "CENTENA" in lot_db and "PLUS" not in lot_db:
    return "CEN.A"
  if "FRUIT" in lot_db or "FRUTI" in lot_db:
    return "FRUI"
  if "GUACAACTIVA" in lot_db or lot_db == "GUACA":
    return "GUACA"
  if "MEGAANIMAL" in lot_db:
    return "MG.A"
  if "CHANCEANIMAL" in lot_db:
    return "CHN.A"
  if "DOMINICANA" in lot_db:
    return "L.RD"
  return None


def _hora_busqueda_columna(col, hora_ampm):
  offset = OFFSET_MINUTOS_PIZARRA.get(col, 0)
  if offset == 0:
    return hora_ampm
  try:
    dt = datetime.strptime(hora_ampm, "%I:%M %p") + timedelta(minutes=offset)
    return dt.strftime("%I:%M %p")
  except Exception:
    return hora_ampm


BLOQUES_PIZARRA = [
    (
        "HORA🎰 L.ACT GRAJ R.ATC",
        ["L.ACT", "GRAJ", "R.ATC"],
        [
            ("08:00 AM", ["L.ACT", "GRAJ"], {}),
            ("09:00 AM", ["L.ACT", "GRAJ", "R.ATC"], {}),
            ("10:00 AM", ["L.ACT", "GRAJ", "R.ATC"], {}),
            ("11:00 AM", ["L.ACT", "GRAJ", "R.ATC"], {}),
            ("12:00 PM", ["L.ACT", "GRAJ", "R.ATC"], {}),
            ("01:00 PM", ["L.ACT", "GRAJ", "R.ATC"], {}),
            ("02:00 PM", ["L.ACT", "GRAJ", "R.ATC"], {}),
            ("03:00 PM", ["L.ACT", "GRAJ", "R.ATC"], {}),
            ("04:00 PM", ["L.ACT", "GRAJ", "R.ATC"], {}),
            ("05:00 PM", ["L.ACT", "GRAJ", "R.ATC"], {}),
            ("06:00 PM", ["L.ACT", "GRAJ", "R.ATC"], {}),
            ("07:00 PM", ["L.ACT", "GRAJ", "R.ATC"], {}),
        ],
    ),
    (
        "HORA🎰G.ARO CHAIM MONJE",
        ["G.ARO", "CHAIM", "MONJE"],
        [
            ("08:00 AM", ["G.ARO", "CHAIM", "MONJE"], {}),
            ("09:00 AM", ["G.ARO", "CHAIM", "MONJE"], {}),
            ("10:00 AM", ["G.ARO", "CHAIM", "MONJE"], {}),
            ("11:00 AM", ["G.ARO", "CHAIM", "MONJE"], {}),
            ("12:00 PM", ["G.ARO", "CHAIM", "MONJE"], {}),
            ("01:00 PM", ["G.ARO", "CHAIM", "MONJE"], {}),
            ("02:00 PM", ["G.ARO", "CHAIM", "MONJE"], {}),
            ("03:00 PM", ["G.ARO", "CHAIM", "MONJE"], {}),
            ("04:00 PM", ["G.ARO", "CHAIM", "MONJE"], {}),
            ("05:00 PM", ["G.ARO", "CHAIM", "MONJE"], {}),
            ("06:00 PM", ["G.ARO", "CHAIM", "MONJE"], {}),
            ("07:00 PM", ["G.ARO", "CHAIM", "MONJE"], {}),
        ],
    ),
    (
        "HORA🎰CA-A CA-B",
        ["CA-A", "CA-B"],
        [
            ("08:00 AM", ["CA-A", "CA-B"], {}),
            ("09:00 AM", ["CA-A", "CA-B"], {}),
            ("10:00 AM", ["CA-A", "CA-B"], {}),
            ("11:00 AM", ["CA-A", "CA-B"], {}),
            ("12:00 PM", ["CA-A", "CA-B"], {}),
            ("01:00 PM", ["CA-A", "CA-B"], {}),
            ("02:00 PM", ["CA-A", "CA-B"], {}),
            ("03:00 PM", ["CA-A", "CA-B"], {}),
            ("04:00 PM", ["CA-A", "CA-B"], {}),
            ("05:00 PM", ["CA-A", "CA-B"], {}),
            ("06:00 PM", ["CA-A", "CA-B"], {}),
            ("07:00 PM", ["CA-A", "CA-B"], {}),
        ],
    ),
    (
        "HORA🎰 L.ANIM L.PANT CEN.A",
        ["L.ANIM", "L.PANT", "CEN.A"],
        [
            ("08:00 AM", ["L.ANIM", "L.PANT", "CEN.A"], {}),
            ("09:00 AM", ["L.ANIM", "L.PANT", "CEN.A"], {}),
            ("10:00 AM", ["L.ANIM", "L.PANT", "CEN.A"], {}),
            ("11:00 AM", ["L.ANIM", "L.PANT", "CEN.A"], {}),
            ("12:00 PM", ["L.ANIM", "L.PANT", "CEN.A"], {}),
            ("01:00 PM", ["L.ANIM", "L.PANT", "CEN.A"], {}),
            ("02:00 PM", ["L.ANIM", "L.PANT", "CEN.A"], {}),
            ("03:00 PM", ["L.ANIM", "L.PANT", "CEN.A"], {}),
            ("04:00 PM", ["L.ANIM", "L.PANT", "CEN.A"], {}),
            ("05:00 PM", ["L.ANIM", "L.PANT", "CEN.A"], {}),
            ("06:00 PM", ["L.ANIM", "L.PANT", "CEN.A"], {}),
            ("07:00 PM", ["L.ANIM", "L.PANT", "CEN.A"], {}),
            ("08:00 PM", ["L.ANIM", "L.PANT", "CEN.A"], {}),
        ],
    ),
    (
        "HORA🎰 L.REAL L.MAX G.MIL",
        ["L.REAL", "L.MAX", "G.MIL"],
        [
            ("08:00 AM", ["L.REAL"], {}),
            ("09:00 AM", ["L.REAL", "L.MAX", "G.MIL"], {}),
            ("10:00 AM", ["L.REAL", "L.MAX", "G.MIL"], {}),
            ("11:00 AM", ["L.REAL", "L.MAX", "G.MIL"], {}),
            ("12:00 PM", ["L.REAL", "L.MAX", "G.MIL"], {}),
            ("01:00 PM", ["L.REAL", "L.MAX", "G.MIL"], {}),
            ("02:00 PM", ["L.REAL", "L.MAX", "G.MIL"], {"G.MIL": "🔕🔕"}),
            ("03:00 PM", ["L.REAL", "L.MAX", "G.MIL"], {"G.MIL": "🔕🔕"}),
            ("04:00 PM", ["L.REAL", "L.MAX", "G.MIL"], {}),
            ("05:00 PM", ["L.REAL", "L.MAX", "G.MIL"], {}),
            ("06:00 PM", ["L.REAL", "L.MAX", "G.MIL"], {}),
            ("07:00 PM", ["L.REAL", "L.MAX", "G.MIL"], {}),
            ("08:00 PM", ["L.REAL", "L.MAX", "G.MIL"], {}),
        ],
    ),
    (
        "HORA🎰COND FRUI TROP",
        ["COND", "FRUI", "TROP"],
        [
            ("09:00 AM", ["COND", "FRUI", "TROP"], {}),
            ("10:00 AM", ["COND", "FRUI", "TROP"], {}),
            ("11:00 AM", ["COND", "FRUI", "TROP"], {}),
            ("12:00 PM", ["COND", "FRUI", "TROP"], {}),
            ("01:00 PM", ["COND", "FRUI", "TROP"], {}),
            ("02:00 PM", ["COND", "FRUI", "TROP"], {}),
            ("03:00 PM", ["COND", "FRUI", "TROP"], {}),
            ("04:00 PM", ["COND", "FRUI", "TROP"], {}),
            ("05:00 PM", ["COND", "FRUI", "TROP"], {}),
            ("06:00 PM", ["COND", "FRUI", "TROP"], {}),
            ("07:00 PM", ["COND", "FRUI", "TROP"], {}),
        ],
    ),
    (
        "HORA🎰G.PLUS C.PLUS  SELV",
        ["G.PLUS", "C.PLUS", "SELV"],
        [
            ("08:15 AM", ["G.PLUS", "C.PLUS", "SELV"], {}),
            ("09:15 AM", ["G.PLUS", "C.PLUS", "SELV"], {}),
            ("10:15 AM", ["G.PLUS", "C.PLUS", "SELV"], {}),
            ("11:15 AM", ["G.PLUS", "C.PLUS", "SELV"], {}),
            ("12:15 PM", ["G.PLUS", "C.PLUS", "SELV"], {}),
            ("01:15 PM", ["G.PLUS", "C.PLUS", "SELV"], {}),
            ("02:15 PM", ["G.PLUS", "C.PLUS", "SELV"], {}),
            ("03:15 PM", ["G.PLUS", "C.PLUS", "SELV"], {}),
            ("04:15 PM", ["G.PLUS", "C.PLUS", "SELV"], {}),
            ("05:15 PM", ["G.PLUS", "C.PLUS", "SELV"], {}),
            ("06:15 PM", ["G.PLUS", "C.PLUS", "SELV"], {}),
            ("07:15 PM", ["G.PLUS", "C.PLUS", "SELV"], {}),
            ("08:15 PM", ["G.PLUS", "C.PLUS", "SELV"], {}),
        ],
    ),
    (
        "HORA🎰G.ITO L.INT G.AZO",
        ["G.ITO", "L.INT", "G.AZO"],
        [
            ("08:30 AM", ["G.ITO", "L.INT"], {}),
            ("09:30 AM", ["G.ITO", "L.INT", "G.AZO"], {}),
            ("10:30 AM", ["G.ITO", "L.INT", "G.AZO"], {}),
            ("11:30 AM", ["G.ITO", "L.INT", "G.AZO"], {}),
            ("12:30 PM", ["G.ITO", "L.INT", "G.AZO"], {}),
            ("01:30 PM", ["G.ITO", "L.INT", "G.AZO"], {}),
            ("02:30 PM", ["G.ITO", "L.INT", "G.AZO"], {"G.AZO": "🔕🔕"}),
            ("03:30 PM", ["G.ITO", "L.INT", "G.AZO"], {"G.AZO": "🔕🔕"}),
            ("04:30 PM", ["G.ITO", "L.INT", "G.AZO"], {}),
            ("05:30 PM", ["G.ITO", "L.INT", "G.AZO"], {}),
            ("06:30 PM", ["G.ITO", "L.INT", "G.AZO"], {}),
            ("07:30 PM", ["G.ITO", "L.INT", "G.AZO"], {}),
            ("08:30 PM", ["G.ITO", "L.INT", "G.AZO"], {}),
        ],
    ),
    (
        "HORA🎰M.GUACA GUACA",
        ["M.GUACA", "GUACA"],
        [
            ("07:30 AM", ["M.GUACA"], {}),
            ("08:30 AM", ["M.GUACA", "GUACA"], {}),
            ("09:30 AM", ["M.GUACA", "GUACA"], {}),
            ("10:30 AM", ["M.GUACA", "GUACA"], {}),
            ("11:30 AM", ["M.GUACA", "GUACA"], {}),
            ("12:30 PM", ["M.GUACA", "GUACA"], {}),
            ("01:30 PM", ["M.GUACA", "GUACA"], {}),
            ("02:30 PM", ["M.GUACA", "GUACA"], {"GUACA": "🔕🔕"}),
            ("03:30 PM", ["M.GUACA", "GUACA"], {}),
            ("04:30 PM", ["M.GUACA", "GUACA"], {}),
            ("05:30 PM", ["M.GUACA", "GUACA"], {}),
            ("06:30 PM", ["M.GUACA", "GUACA"], {}),
            ("07:30 PM", ["M.GUACA", "GUACA"], {}),
        ],
    ),
    (
        "HORA🎰MG.A CHN.A - L.RD",
        ["MG.A", "CHN.A", "L.RD"],
        [
            ("08:00 AM", ["MG.A", "CHN.A", "L.RD"], {}),
            ("09:00 AM", ["MG.A", "CHN.A", "L.RD"], {}),
            ("10:00 AM", ["MG.A", "CHN.A", "L.RD"], {}),
            ("11:00 AM", ["MG.A", "CHN.A", "L.RD"], {}),
            ("12:00 PM", ["MG.A", "CHN.A", "L.RD"], {}),
            ("01:00 PM", ["MG.A", "CHN.A", "L.RD"], {}),
            ("02:00 PM", ["MG.A", "CHN.A", "L.RD"], {}),
            ("03:00 PM", ["MG.A", "CHN.A", "L.RD"], {}),
            ("04:00 PM", ["MG.A", "CHN.A", "L.RD"], {}),
            ("05:00 PM", ["MG.A", "CHN.A", "L.RD"], {}),
            ("06:00 PM", ["MG.A", "CHN.A", "L.RD"], {}),
            ("07:00 PM", ["MG.A", "CHN.A", "L.RD"], {}),
            ("08:00 PM", ["MG.A", "CHN.A", "L.RD"], {}),
        ],
    ),
]


def _formatear_celda_pizarra(codigo_loteria, resultado_raw):
  partes = resultado_raw.split("-", 1)
  num_str = partes[0].strip()
  animal_str = partes[1].strip() if len(partes) > 1 else ""
  animal_norm = re.sub(
      r"[^A-Z]",
      "",
      animal_str.upper()
      .replace("Á", "A")
      .replace("É", "E")
      .replace("Í", "I")
      .replace("Ó", "O")
      .replace("Ú", "U")
      .replace("Ñ", "N"),
  )

  if num_str == "00":
    num_fmt = "00"
  elif num_str == "0":
    num_fmt = "  0"
  else:
    num_fmt = f"{int(num_str):02d}"

  emoji = ""
  for clave_anim, em in EMOJIS_ANIMAL_POR_NOMBRE:
    if clave_anim in animal_norm:
      emoji = em
      break
  if not emoji:
    emoji = "🐾"

  return f"{num_fmt}{emoji}"


def generar_pizarra_consolidada():
  hoy_str = datetime.now().strftime("%Y-%m-%d")
  resultados_map = {}

  try:
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT loteria, hora, resultado FROM sent_results WHERE fecha = ?",
        (hoy_str,),
    )
    filas = cursor.fetchall()
    conn.close()

    for lot_db, hora_db, res_db in filas:
      cod_lot = _resolver_codigo_loteria(lot_db)
      if not cod_lot:
        continue
      try:
        dt_h = datetime.strptime(hora_db.strip().upper(), "%I:%M %p")
        hora_key = dt_h.strftime("%I:%M %p")
      except Exception:
        hora_key = hora_db.strip().upper()
      resultados_map[(cod_lot, hora_key)] = _formatear_celda_pizarra(
          cod_lot, res_db
      )
  except Exception as e:
    logging.warning(f"⚠️ Nota leyendo resultados para pizarra: {e}")

  lineas = [
      "🎄🎁AGENCIA HAROLD JOSÉ🎁🎄",
      "❄️ SEGURIDAD Y CONFIANZA ❄️",
      "⭐ RESULTADOS OFICIALES ⭐",
      "📲 ¡JUEGA AQUÍ! 👇👇",
      "💬 WHATSAPP: 04124489363",
      "📢 CANAL DE RESULTADOS:",
      "https://t.me/resultadosagharoldjose",
      "✨🎅 Más de 6 años brindando confianza y seguridad 🎅✨",
      "🎄⛄🎁🎄⛄🎁🎄⛄🎁🎄⛄",
  ]

  for idx_bloque, (titulo_bloque, _, filas_bloque) in enumerate(
      BLOQUES_PIZARRA
  ):
    lineas.append(titulo_bloque)
    for hora_ampm, cols_activas, fijos_dict in filas_bloque:
      hora_corta = hora_ampm.split(" ")[0]
      valores_fila = []
      hay_alguno_en_fila = False

      for col in cols_activas:
        if col in fijos_dict:
          valores_fila.append(fijos_dict[col])
        else:
          hora_consulta = _hora_busqueda_columna(col, hora_ampm)
          if (col, hora_consulta) in resultados_map:
            valores_fila.append(resultados_map[(col, hora_consulta)])
            hay_alguno_en_fila = True
          elif (col, hora_ampm) in resultados_map:
            valores_fila.append(resultados_map[(col, hora_ampm)])
            hay_alguno_en_fila = True
          else:
            valores_fila.append(None)

      celdas_finales = []
      for val in valores_fila:
        if val is not None:
          celdas_finales.append(val)
        elif hay_alguno_en_fila:
          celdas_finales.append("###")
        else:
          celdas_finales.append("")

      cuerpo_fila = "|".join(celdas_finales)
      if cuerpo_fila:
        lineas.append(f"⏰{hora_corta}:. {cuerpo_fila}")
      else:
        lineas.append(f"⏰{hora_corta}:.")

    if idx_bloque < len(BLOQUES_PIZARRA) - 1:
      lineas.append("❄️🍬❄️🍬❄️🍬❄️🍬❄️🍬❄️")

  lineas.append("🎄🎁🎅 MUCHA SUERTE EN SUS JUGADAS Y ¡FELIZ NAVIDAD! 🎅🎁🎄")
  return "\n".join(lineas)


def publicar_pizarra_consolidada():
  try:
    logging.info("📊 Generando y publicando pizarra consolidada automática...")
    texto_pizarra = generar_pizarra_consolidada()
    enviar_telegram_texto_plano(texto_pizarra, disable_web_preview=True)
  except Exception as e:
    logging.error(f"⚠️ Error publicando pizarra consolidada: {e}")


def _publicar_sorteo_si_corresponde(
    fecha_actual_str, agencia_nombre, nombre_loteria, hora, resultado_final
):
  global regalos_hoy
  es_nuevo = verificar_y_registrar_resultado(
      fecha_actual_str,
      agencia_nombre,
      nombre_loteria,
      hora,
      resultado_final,
  )

  if not es_nuevo:
    return False

  if not es_hora_actual_valida(hora, tolerancia_minutos=40):
    return False

  markup_wa = InlineKeyboardMarkup()
  markup_wa.add(
      InlineKeyboardButton(
          "📲 ESCRIBENOS AL WHATSAPP", url="https://wa.me/584124489363"
      )
  )
  markup_dict = markup_wa.to_dict()

  mensaje_res = (
      "🎯 AGENCIA HAROLD JOSÉ 🎯\n"
      "•••••••••••••••••••••••••••••••••••\n"
      f"🎰 {nombre_loteria}\n"
      f"🕒 {hora}  {resultado_final}\n"
      "•••••••••••••••••••••••••••••••••••\n"
      "📲 WHATSAPP: 04124489363"
  )
  enviado = enviar_telegram_con_botones(mensaje_res, markup_dict)
  if enviado:
    logging.info(
        f"[RESULT SENT] Resultado enviado a Telegram: {nombre_loteria} |"
        f" {hora} | {resultado_final}"
    )
  else:
    logging.error(
        f"[RESULT ERROR] Falló envío a Telegram: {nombre_loteria} | {hora}"
    )

  time.sleep(0.5)

  num_match = re.search(r"^(\d{1,2})", resultado_final)
  if num_match and regalos_hoy:
    num_limpio = num_match.group(1)
    for r_num, r_animal in regalos_hoy:
      if (
          num_limpio.lstrip("0") == r_num.lstrip("0")
          or num_limpio == r_num
      ):
        mensaje_acierto = (
            "🎉🎉 ¡ACERTAMOS! 🎉🎉\n\n✅ 🎁 Regalo del Día\n\n"
            f"🎯 {resultado_final}\n"
            f"🎲 🎰 {nombre_loteria}\n"
            f"🕒 {hora}\n\n📲 WHATSAPP: 04124489363\n\n🍀 ¡Felicidades"
            " a todos los que confiaron en Agencia Harold José!"
        )
        if enviar_telegram_con_botones(mensaje_acierto, markup_dict):
          logging.info(
              "[RESULT SENT] Mensaje de acierto enviado a Telegram:"
              f" {nombre_loteria} | {hora}"
          )
        time.sleep(0.5)
        break
  return True


def _procesar_lista_loterias_json(loterias_list):
  fecha_actual_str = datetime.now().strftime("%Y-%m-%d")
  agencia_nombre = "AGENCIA HAROLD JOSÉ"
  nuevos = 0
  for lot in loterias_list:
    nombre_loteria = limpiar_texto(str(lot.get("nombre", ""))).upper()
    if not nombre_loteria:
      continue
    for s in lot.get("sorteos", []):
      animal = limpiar_texto(str(s.get("animal", ""))).upper()
      numero = limpiar_texto(str(s.get("numero", ""))).upper()
      hora = limpiar_texto(str(s.get("hora", ""))).upper()
      if (
          not animal
          or animal == "PENDIENTE"
          or not numero
          or numero == "--"
          or not hora
      ):
        continue
      resultado_final = f"{numero} - {animal}"
      if _publicar_sorteo_si_corresponde(
          fecha_actual_str,
          agencia_nombre,
          nombre_loteria,
          hora,
          resultado_final,
      ):
        nuevos += 1
  return nuevos


def verificar_resultados():
  global primera_ejecucion

  # 1. FUENTE PRINCIPAL: Lectura directa de https://lotery.winbigvzla.com/resultados
  status_wb, loterias_wb = _extraer_resultados_winbig_directo()
  if status_wb == 200 and loterias_wb:
    _procesar_lista_loterias_json(loterias_wb)
    if primera_ejecucion:
      primera_ejecucion = False
      guardar_estado_disco()
    return

  # 2. RESPALDO SECUNDARIO: Endpoint limpio del Cloudflare Worker
  status_code, data_json = _consultar_worker_limpio()
  if status_code == 200 and isinstance(data_json, dict):
    loterias_list = data_json.get("loterias", [])
    if data_json.get("ok") and isinstance(loterias_list, list) and loterias_list:
      _procesar_lista_loterias_json(loterias_list)
      if primera_ejecucion:
        primera_ejecucion = False
        guardar_estado_disco()
      return


def enviar_respuesta_privada(chat_id, text):
  try:
    http_session.post(
        f"{TG_API_BASE}/bot{TOKEN}/sendMessage",
        json={"chat_id": chat_id, "text": text},
        timeout=8,
    )
  except Exception:
    pass


def procesar_mensajes_privados(message):
  global taquilla_activa_hoy, imagen_taquilla_file_id, imagen_cashea_file_id
  caption = message.caption or message.text or ""
  caption_lower = caption.lower()

  if "taquilla activa" in caption_lower:
    if message.photo:
      taquilla_activa_hoy = True
      imagen_taquilla_file_id = message.photo[-1].file_id
      guardar_estado_disco()
      guardar_respaldo_en_telegram("taquilla", imagen_taquilla_file_id)
      enviar_telegram_foto(imagen_taquilla_file_id, caption_taquilla)
      logging.info("✅ Taquilla activada y publicada con la imagen adjunta.")
      enviar_respuesta_privada(
          message.chat.id,
          "✅ ¡Taquilla activada y publicada en el canal! Se reenviará"
          " automáticamente a las 3:00 PM.",
      )
    else:
      taquilla_activa_hoy = True
      guardar_estado_disco()
      enviar_telegram(caption_taquilla, disable_web_preview=True)
      logging.info("✅ Taquilla activada por texto.")

  elif "cashea" in caption_lower:
    if message.photo:
      imagen_cashea_file_id = message.photo[-1].file_id
      guardar_estado_disco()
      guardar_respaldo_en_telegram("cashea", imagen_cashea_file_id)
      enviar_respuesta_privada(
          message.chat.id,
          "✅ ¡Imagen de Cashea guardada en la nube de Telegram! Ya no se"
          " borrará aunque Render se reinicie mañana.",
      )
      logging.info(
          f"✅ Imagen de Cashea registrada en nube: {imagen_cashea_file_id}"
      )
    else:
      enviar_respuesta_privada(
          message.chat.id,
          "ℹ️ Por favor adjunta la imagen con la palabra 'cashea' para"
          " actualizarla correctamente.",
      )


@bot.message_handler(content_types=["photo"])
def handle_photos(message):
  procesar_mensajes_privados(message)


@bot.channel_post_handler(content_types=["photo"])
def handle_channel_posts_photos(message):
  procesar_mensajes_privados(message)


@bot.message_handler(func=lambda msg: True, content_types=["text"])
def handle_text_messages(message):
  procesar_mensajes_privados(message)


def procesar_limpieza_y_envio_animalitos(text):
  texto_lower = text.lower()
  if (
      "resultado programado" in texto_lower
      or "resultados animalitos" in texto_lower
  ):
    clave_corte = (
        "resultados animalitos"
        if "resultados animalitos" in texto_lower
        else "resultado programado"
    )
    pos = texto_lower.find(clave_corte)
    texto_limpio = text[pos:].strip()
    mensaje_completo = f"{HEADER_RESULTADOS}\n\n{texto_limpio}"
    enviar_telegram(mensaje_completo, disable_web_preview=True)
    logging.info("✅ Mensaje programado / animalitos enviado con éxito.")
    return True
  return False


@bot.channel_post_handler(func=lambda message: True)
def handle_channel_posts(message):
  text = message.text or message.caption or ""
  procesar_limpieza_y_envio_animalitos(text)


def iniciar_scheduler():
  scheduler.add_job(limpiar_memoria_diaria, "cron", hour=0, minute=0)
  scheduler.add_job(enviar_saludo_madrugada, "cron", hour=6, minute=30)
  scheduler.add_job(enviar_piramide_diaria, "cron", hour=6, minute=31)
  scheduler.add_job(enviar_regalos_agencia, "cron", hour=6, minute=45)
  scheduler.add_job(enviar_saludo_matutino, "cron", hour=7, minute=0)
  scheduler.add_job(enviar_tasa_dolar, "cron", hour=6, minute=30)
  scheduler.add_job(enviar_tasa_dolar, "cron", hour=18, minute=30)

  # 4 horarios diarios de publicidad para tu Portal Web App
  scheduler.add_job(enviar_anuncio_portal_app, "cron", hour=7, minute=45)
  scheduler.add_job(enviar_anuncio_portal_app, "cron", hour=12, minute=30)
  scheduler.add_job(enviar_anuncio_portal_app, "cron", hour=17, minute=30)
  scheduler.add_job(enviar_anuncio_portal_app, "cron", hour=21, minute=9)

  scheduler.add_job(enviar_anuncio_publicitario, "cron", hour=7, minute=0)
  scheduler.add_job(enviar_anuncio_publicitario, "cron", hour=15, minute=0)
  scheduler.add_job(enviar_anuncio_publicitario, "cron", hour=18, minute=0)

  scheduler.add_job(enviar_anuncio_cashea, "cron", hour="9-16", minute=0)
  scheduler.add_job(enviar_anuncio_cashea, "cron", hour=16, minute=30)

  scheduler.add_job(enviar_aviso_tiempo_cumplido, "cron", hour="7-19", minute=55)
  scheduler.add_job(tarea_envio_programado_taquilla, "cron", hour=15, minute=0)
  scheduler.add_job(tarea_minuto_diez, "cron", hour="7-17", minute=10, second=0)
  scheduler.add_job(
      publicar_pizarra_consolidada,
      "cron",
      hour="8-20",
      minute=10,
      second=8,
      misfire_grace_time=300,
      coalesce=True,
  )
  scheduler.add_job(
      publicar_pizarra_consolidada,
      "cron",
      hour="7-20",
      minute=50,
      second=0,
      misfire_grace_time=300,
      coalesce=True,
  )
  scheduler.add_job(enviar_mensaje_cierre, "cron", hour=21, minute=10)
  scheduler.add_job(
      verificar_resultados,
      "interval",
      seconds=45,
      max_instances=1,
      misfire_grace_time=60,
      coalesce=True,
  )

  scheduler.start()
  logging.info("✅ Scheduler iniciado correctamente.")
  verificar_resultados()


def iniciar_polling():
  offset = 0
  logging.info("📡 Escuchando mensajes y fotos vía Cloudflare Worker...")
  while True:
    try:
      url = f"{TG_API_BASE}/bot{TOKEN}/getUpdates"
      resp = http_session.get(
          url, params={"offset": offset, "timeout": 15}, timeout=20
      )
      if resp.status_code == 200:
        data = resp.json()
        if data.get("ok"):
          updates = [
              telebot.types.Update.de_json(u) for u in data.get("result", [])
          ]
          if updates:
            offset = updates[-1].update_id + 1
            bot.process_new_updates(updates)
      else:
        time.sleep(5)
    except Exception:
      time.sleep(5)


def arrancar_servicios_fondo():
  global servicios_iniciados
  if servicios_iniciados:
    return
  servicios_iniciados = True
  logging.info("🚀 Inicializando servicios de Agencia Harold José...")
  Thread(target=iniciar_scheduler, daemon=True).start()
  Thread(target=iniciar_polling, daemon=True).start()


arrancar_servicios_fondo()

if __name__ == "__main__":
  port = int(os.environ.get("PORT", 5000))
  app.run(host="0.0.0.0", port=port, use_reloader=False)
