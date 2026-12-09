"""
almacenamiento.py
-----------------
Guarda los mensajes de ánimo y la configuración del bot.

Funciona de dos formas, sin que tengas que cambiar nada en main.py:
  - En Replit: usa la base de datos de Replit (clave-valor).
  - En tu computadora: usa un archivo local llamado datos.json.

Concepto nuevo — "clave-valor":
  Es como un diccionario de Python que sobrevive aunque apagues el bot.
  Guardas algo con un nombre (clave) y lo recuperas con ese mismo nombre.
"""

import json
import os
from collections.abc import Mapping, Sequence
from pathlib import Path

# Nombres (claves) con los que guardamos cada dato
CLAVE_MENSAJES = "mensajes_animo"
CLAVE_RESPONDIENDO = "respondiendo"

# Archivo que se usa cuando NO estamos en Replit
RUTA_JSON = Path(__file__).parent / "datos.json"


# ---------------------------------------------------------------------------
# Opción 1: archivo JSON local
# ---------------------------------------------------------------------------
class AlmacenJSON:
    """Guarda los datos en un archivo JSON (ideal para correr el bot local)."""

    def __init__(self, ruta: Path = RUTA_JSON):
        self.ruta = ruta

    def _leer_todo(self) -> dict:
        """Lee el archivo completo. Si no existe o está dañado, devuelve {}."""
        if not self.ruta.exists():
            return {}
        try:
            return json.loads(self.ruta.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as error:
            print(f"⚠️  No se pudo leer {self.ruta.name}: {error}. Se usará vacío.")
            return {}

    def obtener(self, clave: str, valor_por_defecto=None):
        """Devuelve el valor guardado en 'clave', o el valor por defecto."""
        return self._leer_todo().get(clave, valor_por_defecto)

    def guardar(self, clave: str, valor) -> None:
        """Guarda 'valor' en 'clave' y escribe el archivo en disco."""
        datos = self._leer_todo()
        datos[clave] = valor
        self.ruta.write_text(
            json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8"
        )


# ---------------------------------------------------------------------------
# Opción 2: base de datos de Replit
# ---------------------------------------------------------------------------
def _a_tipo_normal(valor):
    """
    Replit devuelve listas y diccionarios "especiales" (ObservedList,
    ObservedDict). Los convertimos a list/dict normales para evitar sorpresas.
    """
    if isinstance(valor, (str, bytes, bool, int, float)) or valor is None:
        return valor
    if isinstance(valor, Mapping):
        return {k: _a_tipo_normal(v) for k, v in valor.items()}
    if isinstance(valor, Sequence):
        return [_a_tipo_normal(v) for v in valor]
    return valor


class AlmacenReplit:
    """Guarda los datos en la base de datos integrada de Replit."""

    def __init__(self):
        from replit import db  # solo existe/funciona dentro de Replit

        self._db = db

    def obtener(self, clave: str, valor_por_defecto=None):
        """Devuelve el valor guardado en 'clave', o el valor por defecto."""
        if clave not in self._db.keys():
            return valor_por_defecto
        return _a_tipo_normal(self._db[clave])

    def guardar(self, clave: str, valor) -> None:
        """Guarda 'valor' en 'clave'."""
        self._db[clave] = valor


def crear_almacen():
    """
    Elige automáticamente dónde guardar:
    Replit si está disponible; si no, el archivo datos.json.
    """
    if os.getenv("REPLIT_DB_URL"):
        try:
            print("💾 Usando la base de datos de Replit.")
            return AlmacenReplit()
        except ImportError:
            print("⚠️  Falta el paquete 'replit'. Se usará datos.json.")
    print(f"💾 Usando archivo local: {RUTA_JSON.name}")
    return AlmacenJSON()


# ---------------------------------------------------------------------------
# Funciones de alto nivel (las que usa main.py)
# ---------------------------------------------------------------------------
def obtener_mensajes(almacen) -> list[str]:
    """Devuelve la lista de mensajes de ánimo guardados por los usuarios."""
    return list(almacen.obtener(CLAVE_MENSAJES, []))


def agregar_mensaje(almacen, texto: str) -> int:
    """Agrega un mensaje de ánimo y devuelve cuántos hay en total."""
    mensajes = obtener_mensajes(almacen)
    mensajes.append(texto)
    almacen.guardar(CLAVE_MENSAJES, mensajes)
    return len(mensajes)


def eliminar_mensaje(almacen, numero: int) -> str:
    """
    Elimina el mensaje con el número que se ve en $list (empieza en 1).
    Devuelve el texto eliminado.
    Lanza IndexError si la lista está vacía o el número no existe.
    """
    mensajes = obtener_mensajes(almacen)
    if not mensajes:
        raise IndexError("No hay mensajes guardados.")
    if numero < 1 or numero > len(mensajes):
        raise IndexError(f"El número debe estar entre 1 y {len(mensajes)}.")
    eliminado = mensajes.pop(numero - 1)  # la lista de Python empieza en 0
    almacen.guardar(CLAVE_MENSAJES, mensajes)
    return eliminado


def esta_respondiendo(almacen) -> bool:
    """¿Están activadas las respuestas automáticas? (por defecto: sí)."""
    return bool(almacen.obtener(CLAVE_RESPONDIENDO, True))


def cambiar_respondiendo(almacen, activo: bool) -> None:
    """Activa (True) o desactiva (False) las respuestas automáticas."""
    almacen.guardar(CLAVE_RESPONDIENDO, activo)
