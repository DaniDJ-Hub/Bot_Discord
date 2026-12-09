# 🤖 Bot de Discord de Motivación (Python + discord.py 2.x)

Versión actualizada del proyecto de freeCodeCamp (Beau Carnes): responde comandos, da frases inspiradoras desde **zenquotes.io** y anima a quien escribe palabras tristes.

---

## 1. Crear el bot en el Discord Developer Portal

1. Entra a <https://discord.com/developers/applications> → **New Application** → ponle nombre → **Create**.
2. Menú izquierdo → **Bot**.
3. **Reset Token** → **Copy**. Guárdalo un momento (solo se muestra una vez).

   > 🔑 **Token** = la "contraseña" del bot. Quien lo tenga controla tu bot. Nunca lo pegues en el código ni lo subas a GitHub.

4. En la misma pestaña, baja a **Privileged Gateway Intents** → activa **MESSAGE CONTENT INTENT** → **Save Changes**.

   > 📡 **Intent** = permiso para recibir cierto tipo de evento. Sin este, el bot ve que llegó un mensaje pero su texto llega vacío.

5. Menú izquierdo → **OAuth2** → **URL Generator**:
   - **Scopes:** marca `bot`
   - **Bot Permissions:** `View Channels`, `Send Messages`, `Read Message History`
6. Copia la URL generada abajo, ábrela en el navegador, elige tu servidor → **Autorizar**.

   > Necesitas ser admin (o tener "Gestionar servidor") en ese servidor.

El bot aparecerá en el servidor como **desconectado** hasta que ejecutes el código.

---

## 2. Guardar el token en Replit Secrets

1. Crea un Repl de **Python** y sube estos archivos (o pégalos).
2. Panel **Tools** → **Secrets** (ícono de candado).
3. **Key:** `DISCORD_TOKEN` · **Value:** el token copiado → **Add Secret**.

> 🔐 **Secret** = variable de entorno privada. El código la lee con `os.getenv("DISCORD_TOKEN")` y nadie más la ve, aunque compartas el Repl.

**Base de datos:** el código detecta Replit solo (variable `REPLIT_DB_URL`). Si no la ves en tus Secrets/entorno, abre la herramienta **Database / Key-Value Store** en el panel de Tools una vez para crearla. Si no existe, el bot usa `datos.json` sin fallar.

### Opción local (en tu computadora)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   ·   Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Crea un archivo `.env` junto a `main.py`:

```env
DISCORD_TOKEN=pega_aqui_tu_token
```

Ejecuta:

```bash
python main.py
```

---

## 3. Estructura del proyecto

```text
bot-discord-motivacion/
├── main.py            # El bot: eventos, comandos y lógica
├── almacenamiento.py  # Guarda mensajes (Replit DB o datos.json)
├── keep_alive.py      # Mini servidor web (Flask) para Replit
├── requirements.txt   # Librerías necesarias
├── .gitignore         # Evita subir .env y datos.json
└── datos.json         # (se crea solo al usar el bot en local)
```

### ¿Cómo fluye un mensaje?

1. Alguien escribe → Discord avisa al bot (`on_message`).
2. Si lo escribió un bot → se ignora (evita bucles infinitos).
3. Si empieza con `$` → busca el comando en la tabla `COMANDOS` y responde.
4. Si no, y contiene una palabra triste y las respuestas están activas → manda un mensaje de ánimo aleatorio.

### Conceptos nuevos en el código

| Concepto | Qué es, en una línea |
|---|---|
| `async` / `await` | Permite al bot atender a muchos usuarios sin quedarse esperando a uno solo. |
| `@cliente.event` | Registra una función que reacciona a algo que pasa en Discord. |
| `asyncio.to_thread` | Corre `requests` (que bloquea) en otro hilo para no congelar el bot. |
| Expresión regular (`re`) | Busca "sad" como palabra completa, para que "Sadie" no active el ánimo. |
| `try` / `except` | Atrapa errores (API caída, número inválido) y responde con un mensaje claro. |

---

## 4. Ejemplo de uso en Discord

| Tú escribes | El bot responde |
|---|---|
| `$hello` | ¡Hola, Javier! 👋 |
| `$inspire` | "Haz hoy lo que otros no." — Anónimo |
| `$list` (vacío) | 📭 No hay mensajes guardados. Agrega uno con `$new <mensaje>`. |
| `$new ¡Sigue así!` | ✅ Mensaje agregado. Ahora hay 1 guardado(s). |
| `$new Vas bien` | ✅ Mensaje agregado. Ahora hay 2 guardado(s). |
| `$list` | 📋 Mensajes de ánimo guardados: 1. ¡Sigue así! 2. Vas bien |
| `$del 5` | ❌ El número debe estar entre 1 y 2. |
| `$del abc` | 🔢 Indica el número del mensaje. Ej: `$del 2` |
| `$del 1` | 🗑️ Eliminado: "¡Sigue así!" |
| `Estoy triste hoy` | (mensaje de ánimo aleatorio, ej. "Un mal día no es una mala vida.") |
| `$responding false` | 🔕 Respuestas automáticas desactivadas. |
| `I feel sad` | (no responde: están desactivadas) |
| `$responding true` | 🔔 Respuestas automáticas activadas. |
| `$help` | Lista de comandos |

> Los números de `$del` son los que ves en `$list` (empiezan en 1, no en 0).
> Si zenquotes falla o te limita (≈5 peticiones cada 30 s), `$inspire` responde con una frase de respaldo en vez de romperse.

---

## 5. Errores comunes y cómo resolverlos

| Síntoma | Causa | Solución |
|---|---|---|
| ❌ Falta `DISCORD_TOKEN` | El Secret no existe o tiene otro nombre | Revisa que la Key sea exactamente `DISCORD_TOKEN`. |
| ❌ Token inválido (`LoginFailure`) | Token mal copiado o regenerado | Developer Portal → Bot → **Reset Token** → actualiza el Secret. |
| ❌ Falta activar `MESSAGE CONTENT INTENT` | Intent apagado en el portal | Bot → Privileged Gateway Intents → activar → **Save Changes**. |
| El bot está en línea pero no responde | No tiene permiso en ese canal, o intent sin guardar | Verifica permisos del rol del bot en el canal (Ver canal / Enviar mensajes). |
| El bot responde dos veces | Hay dos copias corriendo (Replit + local, o dos pestañas) | Detén una. Solo debe haber una instancia por token. |
| `ModuleNotFoundError: discord` | Librerías no instaladas | `pip install -r requirements.txt` (en Replit: pestaña Packages o Shell). |
| `$inspire` siempre da la frase de respaldo | API caída, sin internet o límite alcanzado | Espera 30 s. Revisa la consola: muestra el error exacto. |
| `$list` vacío tras reiniciar en local | Se borró `datos.json` | Es normal si lo eliminaste; los datos viven en ese archivo. |
| `Address already in use` (puerto 8080) | Otro programa usa el puerto | El `keep_alive` solo corre en Replit; en local no lo actives (`KEEP_ALIVE` vacío). |
| El bot se apaga después de un rato en Replit | Replit duerme los repls gratuitos | Ver la nota de abajo ⬇️ |

---

## ⚠️ Sobre el 24/7 en Replit (actualizado)

El truco del tutorial original (Flask + UptimeRobot haciendo ping) **ya no funciona**: Replit bloqueó esos pings a los dominios `repl.co`. Opciones reales:

- **Replit Deployments → Reserved VM (Background Worker):** de pago, es la vía oficial para bots 24/7.
- **Otro hosting:** un VPS barato, Railway, Fly.io, etc.
- **Local:** corre mientras tu computadora esté prendida.

`keep_alive.py` se queda en el proyecto porque sigue siendo útil como "endpoint de salud" (abres la URL y ves si el bot vive), pero por sí solo no garantiza el 24/7.

---

## 🔒 Seguridad

- Si alguna vez tu token se filtra (lo pegaste en código, lo subiste a GitHub): **Reset Token** de inmediato.
- `.gitignore` ya excluye `.env` y `datos.json`.