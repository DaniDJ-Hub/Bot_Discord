"""
main.py
-------
Bot de Discord de motivación (basado en el tutorial de freeCodeCamp,
actualizado a discord.py 2.x).

Comandos:
  $hello                 → saludo
  $inspire               → frase inspiradora (API zenquotes.io)
  $new <mensaje>         → agrega un mensaje de ánimo
  $del <número>          → elimina un mensaje (número que ves en $list)
  $list                  → lista los mensajes guardados
  $responding true|false → activa/desactiva respuestas automáticas
  $help                  → muestra esta ayuda
"""

import asyncio
import os
import random
import re

import discord
import requests

from almacenamiento import (
    agregar_mensaje,
    cambiar_respondiendo,
    crear_almacen,
    eliminar_mensaje,
    esta_respondiendo,
    obtener_mensajes,
)
from keep_alive import keep_alive

# Si existe un archivo .env (uso local), cargamos sus variables.
# En Replit no hace falta: los Secrets ya son variables de entorno.
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------
PREFIJO = "$"
URL_API_FRASES = "https://zenquotes.io/api/random"
TIEMPO_MAXIMO_API = 10  # segundos antes de rendirse con la API
LIMITE_DISCORD = 2000  # máximo de caracteres por mensaje en Discord

FRASE_DE_RESPALDO = (
    "“El éxito es la suma de pequeños esfuerzos repetidos día tras día.” "
    "— Robert Collier\n_(La API de frases no respondió; esta es de respaldo.)_"
)

PALABRAS_TRISTES = [
    "sad", "depressed", "unhappy", "angry", "miserable", "depressing",
    "triste", "deprimido", "deprimida", "enojado", "enojada",
]

MENSAJES_INICIALES = [
    "Cheer up!",
    "Hang in there.",
    "You are a great person!",
    "¡Ánimo, tú puedes con esto! 💪",
    "Un mal día no es una mala vida.",
]

# Expresión regular que busca las palabras tristes como palabras completas
# (así "sad" no coincide dentro de "Sadie"). re.IGNORECASE ignora mayúsculas.
PATRON_TRISTE = re.compile(
    r"\b(" + "|".join(map(re.escape, PALABRAS_TRISTES)) + r")\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Conexión con Discord
# ---------------------------------------------------------------------------
# Concepto nuevo — "intents":
#   Son permisos que declaras sobre qué eventos quieres recibir.
#   message_content es "privilegiado": también se activa en el Developer Portal.
intents = discord.Intents.default()
intents.message_content = True

cliente = discord.Client(intents=intents)
almacen = crear_almacen()


# ---------------------------------------------------------------------------
# Funciones auxiliares
# ---------------------------------------------------------------------------
def obtener_frase() -> str:
    """
    Pide una frase a zenquotes.io y la devuelve formateada.
    Si la API falla, tarda demasiado o nos limita, devuelve una frase de respaldo.
    """
    try:
        respuesta = requests.get(URL_API_FRASES, timeout=TIEMPO_MAXIMO_API)
        respuesta.raise_for_status()  # lanza error si el código HTTP no es 2xx
        datos = respuesta.json()
        frase = datos[0]["q"]
        autor = datos[0]["a"]
    except (requests.RequestException, ValueError, KeyError, IndexError) as error:
        print(f"⚠️  Error consultando la API de frases: {error}")
        return FRASE_DE_RESPALDO

    # zenquotes limita a ~5 peticiones cada 30 s; cuando te pasas,
    # responde con un "falso" mensaje cuyo autor es zenquotes.io
    if autor.lower() == "zenquotes.io":
        print("⚠️  Límite de la API alcanzado.")
        return FRASE_DE_RESPALDO

    return f"“{frase}” — {autor}"


def contiene_palabra_triste(texto: str) -> bool:
    """Devuelve True si el texto contiene alguna palabra triste."""
    return PATRON_TRISTE.search(texto) is not None


def todos_los_mensajes_de_animo() -> list[str]:
    """Une los mensajes iniciales con los que agregaron los usuarios."""
    return MENSAJES_INICIALES + obtener_mensajes(almacen)


def separar_comando(contenido: str) -> tuple[str, str]:
    """
    Separa "$new Hola mundo" en ("$new", "Hola mundo").
    El comando se pasa a minúsculas para aceptar $HELLO, $Hello, etc.
    """
    partes = contenido.strip().split(maxsplit=1)
    comando = partes[0].lower()
    argumento = partes[1].strip() if len(partes) > 1 else ""
    return comando, argumento


def recortar(texto: str) -> str:
    """Corta el texto si supera el límite de Discord (2000 caracteres)."""
    if len(texto) <= LIMITE_DISCORD:
        return texto
    return texto[: LIMITE_DISCORD - 20] + "\n… (lista recortada)"


# ---------------------------------------------------------------------------
# Comandos: cada uno recibe el mensaje y el argumento, y devuelve la respuesta
# ---------------------------------------------------------------------------
async def comando_hello(mensaje: discord.Message, argumento: str) -> str:
    """$hello → saluda al autor del mensaje."""
    return f"¡Hola, {mensaje.author.display_name}! 👋"


async def comando_inspire(mensaje: discord.Message, argumento: str) -> str:
    """$inspire → frase inspiradora de la API."""
    # requests es "bloqueante": lo corremos en otro hilo para que el bot
    # no se congele mientras espera la respuesta de internet.
    return await asyncio.to_thread(obtener_frase)


async def comando_new(mensaje: discord.Message, argumento: str) -> str:
    """$new <mensaje> → guarda un nuevo mensaje de ánimo."""
    if not argumento:
        return "✏️ Escribe el mensaje después del comando. Ej: `$new ¡Sigue adelante!`"
    total = agregar_mensaje(almacen, argumento)
    return f"✅ Mensaje agregado. Ahora hay {total} guardado(s)."


async def comando_del(mensaje: discord.Message, argumento: str) -> str:
    """$del <número> → elimina un mensaje usando el número de $list."""
    if not argumento.isdigit():
        return "🔢 Indica el número del mensaje. Ej: `$del 2` (consulta `$list`)."
    try:
        eliminado = eliminar_mensaje(almacen, int(argumento))
    except IndexError as error:
        return f"❌ {error}"
    return f"🗑️ Eliminado: “{eliminado}”"


async def comando_list(mensaje: discord.Message, argumento: str) -> str:
    """$list → muestra los mensajes guardados, numerados desde 1."""
    mensajes = obtener_mensajes(almacen)
    if not mensajes:
        return "📭 No hay mensajes guardados. Agrega uno con `$new <mensaje>`."
    lineas = [f"{i}. {texto}" for i, texto in enumerate(mensajes, start=1)]
    return recortar("📋 **Mensajes de ánimo guardados:**\n" + "\n".join(lineas))


async def comando_responding(mensaje: discord.Message, argumento: str) -> str:
    """$responding true|false → activa o desactiva las respuestas automáticas."""
    valor = argumento.lower()
    if valor == "true":
        cambiar_respondiendo(almacen, True)
        return "🔔 Respuestas automáticas **activadas**."
    if valor == "false":
        cambiar_respondiendo(almacen, False)
        return "🔕 Respuestas automáticas **desactivadas**."
    estado = "activadas" if esta_respondiendo(almacen) else "desactivadas"
    return f"ℹ️ Ahora están **{estado}**. Usa `$responding true` o `$responding false`."


async def comando_help(mensaje: discord.Message, argumento: str) -> str:
    """$help → lista de comandos."""
    return (
        "**Comandos disponibles:**\n"
        "`$hello` · saludo\n"
        "`$inspire` · frase inspiradora\n"
        "`$new <mensaje>` · agregar mensaje de ánimo\n"
        "`$del <número>` · eliminar mensaje\n"
        "`$list` · ver mensajes guardados\n"
        "`$responding true|false` · respuestas automáticas"
    )


# Tabla que conecta cada comando con su función
COMANDOS = {
    "$hello": comando_hello,
    "$inspire": comando_inspire,
    "$new": comando_new,
    "$del": comando_del,
    "$list": comando_list,
    "$responding": comando_responding,
    "$help": comando_help,
}


# ---------------------------------------------------------------------------
# Eventos de Discord
# ---------------------------------------------------------------------------
# Concepto nuevo — "evento":
#   Discord avisa al bot cuando pasa algo (se conectó, llegó un mensaje...).
#   @cliente.event registra la función que reacciona a ese aviso.
@cliente.event
async def on_ready() -> None:
    """Se ejecuta una vez, cuando el bot terminó de conectarse."""
    print(f"🤖 Conectado como {cliente.user} (id: {cliente.user.id})")


@cliente.event
async def on_message(mensaje: discord.Message) -> None:
    """Se ejecuta con cada mensaje nuevo en los canales que el bot puede ver."""
    # 1) Ignorar mensajes de bots (incluido él mismo) para evitar bucles
    if mensaje.author.bot:
        return

    contenido = mensaje.content

    # 2) ¿Es un comando?
    if contenido.startswith(PREFIJO):
        comando, argumento = separar_comando(contenido)
        manejador = COMANDOS.get(comando)
        if manejador is not None:
            respuesta = await manejador(mensaje, argumento)
            await mensaje.channel.send(respuesta)
        return

    # 3) ¿Mensaje triste y respuestas activadas? → mensaje de ánimo aleatorio
    if esta_respondiendo(almacen) and contiene_palabra_triste(contenido):
        await mensaje.channel.send(random.choice(todos_los_mensajes_de_animo()))


# ---------------------------------------------------------------------------
# Punto de entrada
# ---------------------------------------------------------------------------
def obtener_token() -> str:
    """Lee el token desde la variable de entorno DISCORD_TOKEN (nunca del código)."""
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise SystemExit(
            "❌ Falta DISCORD_TOKEN. En Replit agrégalo en Secrets; "
            "en local, créalo en un archivo .env."
        )
    return token


def main() -> None:
    """Arranca el servidor keep_alive (solo en Replit) y luego el bot."""
    token = obtener_token()

    # En Replit (o si lo pides con KEEP_ALIVE=1) levantamos la mini web
    if os.getenv("REPL_ID") or os.getenv("KEEP_ALIVE") == "1":
        keep_alive()

    try:
        cliente.run(token)
    except discord.LoginFailure:
        print("❌ Token inválido. Genera uno nuevo en el Developer Portal (Reset Token).")
    except discord.PrivilegedIntentsRequired:
        print(
            "❌ Falta activar 'MESSAGE CONTENT INTENT' en el Developer Portal "
            "(pestaña Bot → Privileged Gateway Intents)."
        )


if __name__ == "__main__":
    main()
