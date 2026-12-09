"""
keep_alive.py
-------------
Levanta un servidor web mínimo (Flask) en un hilo aparte.

Concepto nuevo — "hilo" (thread):
  Permite que dos cosas corran al mismo tiempo en el mismo programa.
  Aquí: el bot de Discord en el hilo principal y la página web en otro.

¿Para qué sirve?
  Replit "duerme" los proyectos sin actividad. Una URL que responde
  permite comprobar que el bot sigue vivo.

⚠️ Importante (2024 en adelante):
  Replit ya no permite que servicios como UptimeRobot hagan "ping" para
  mantener despierto un repl gratuito. Para 24/7 real usa un Deployment
  de Replit (Reserved VM) u otro hosting. Este archivo sigue siendo útil
  como "endpoint de salud" (para verificar que el bot vive).
"""

import os
from threading import Thread

from flask import Flask

app = Flask(__name__)


@app.route("/")
def inicio() -> str:
    """Página que responde cuando alguien visita la URL del proyecto."""
    return "✅ El bot está vivo."


def _ejecutar_servidor() -> None:
    """Arranca Flask escuchando en todas las interfaces (necesario en Replit)."""
    puerto = int(os.getenv("PORT", "8080"))
    app.run(host="0.0.0.0", port=puerto)


def keep_alive() -> None:
    """Inicia el servidor web en segundo plano sin bloquear al bot."""
    hilo = Thread(target=_ejecutar_servidor, daemon=True)  # daemon: muere con el bot
    hilo.start()
