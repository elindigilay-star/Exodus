"""Configuración central de EXODUS Contable.

Todo el proyecto (contabilidad, inventario, nómina y configuración) usa esta
misma configuración y una sola base de datos MySQL.

Los valores se pueden cambiar sin tocar el código con variables de entorno:

    EXODUS_DB_HOST       (por defecto 127.0.0.1)
    EXODUS_DB_PORT       (por defecto 3306)
    EXODUS_DB_USER       (por defecto root)
    EXODUS_DB_PASSWORD   (por defecto vacío)
    EXODUS_DB_NAME       (por defecto sistema_contable)
    EXODUS_SECRET_KEY    (si no se define, se genera en instance/secret_key)
    EXODUS_DEBUG         "1" para activar el depurador de Flask
    EXODUS_HOST          (por defecto 127.0.0.1)
    EXODUS_PORT          (por defecto 5000)
    EXODUS_DEMO          "0" para no crear usuarios de demostración

    Envío de colillas de nómina por correo:
    EXODUS_SMTP_HOST       servidor SMTP (si está vacío, el envío está desactivado)
    EXODUS_SMTP_PORT       (por defecto 587)
    EXODUS_SMTP_USER       usuario SMTP (opcional)
    EXODUS_SMTP_PASSWORD   contraseña SMTP (opcional)
    EXODUS_SMTP_FROM       remitente (por defecto EXODUS_SMTP_USER)
    EXODUS_SMTP_SECURITY   "starttls" (default), "ssl" o "none"
    EXODUS_SMTP_TIMEOUT    segundos de espera (por defecto 15)
"""

import os
import re
import secrets

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INSTANCE_DIR = os.environ.get("EXODUS_INSTANCE_DIR") or os.path.join(BASE_DIR, "instance")
RUTA_SECRET_KEY = os.path.join(INSTANCE_DIR, "secret_key")


def _leer_env():
    """Devuelve las variables del archivo .env de la raíz del proyecto.

    No modifica ``os.environ``; sirve para poder releer el archivo cuando se
    edita (por ejemplo, al corregir la contraseña de correo).
    """
    ruta = os.path.join(os.path.dirname(BASE_DIR), ".env")
    datos = {}
    if not os.path.exists(ruta):
        return datos
    try:
        with open(ruta, encoding="utf-8") as archivo:
            for linea in archivo:
                linea = linea.strip()
                if not linea or linea.startswith("#") or "=" not in linea:
                    continue
                clave, valor = linea.split("=", 1)
                clave = clave.strip()
                valor = valor.strip().strip('"').strip("'")
                if clave:
                    datos[clave] = valor
    except OSError:
        # Si el archivo no se puede leer, se usan solo las variables de Windows.
        pass
    return datos


# Claves que llegaron desde el .env en el arranque. Las variables definidas
# directamente en Windows no se incluyen aquí y por eso tienen prioridad.
_ENV_ARCHIVO = set()


def _cargar_env():
    """Carga variables desde el archivo .env de la raíz del proyecto.

    Se usa ``setdefault`` para que una variable definida en Windows tenga
    prioridad. Así la app funciona igual desde PowerShell, CMD o el .bat.
    """
    datos = _leer_env()
    for clave, valor in datos.items():
        if clave not in os.environ:
            os.environ[clave] = valor
            _ENV_ARCHIVO.add(clave)


_cargar_env()


def _booleano(nombre, defecto=False):
    """Lee una variable de entorno como booleano ("1", "true", "si", ...)."""
    valor = os.environ.get(nombre)
    if valor is None:
        return defecto
    return valor.strip().lower() in ("1", "true", "yes", "si", "sí", "on")


def clave_secreta():
    """Devuelve la clave de sesión sin dejarla escrita en el repositorio.

    Prioridad:
      1. Variable de entorno EXODUS_SECRET_KEY.
      2. Archivo instance/secret_key (se crea la primera vez).
    """
    desde_entorno = os.environ.get("EXODUS_SECRET_KEY")
    if desde_entorno:
        return desde_entorno

    os.makedirs(INSTANCE_DIR, exist_ok=True)
    if os.path.exists(RUTA_SECRET_KEY):
        with open(RUTA_SECRET_KEY, encoding="utf-8") as archivo:
            clave = archivo.read().strip()
        if clave:
            return clave

    clave = secrets.token_hex(32)
    with open(RUTA_SECRET_KEY, "w", encoding="utf-8") as archivo:
        archivo.write(clave)
    return clave


DB_HOST = os.environ.get("EXODUS_DB_HOST", "127.0.0.1")
DB_PORT = int(os.environ.get("EXODUS_DB_PORT", "3306"))
DB_USER = os.environ.get("EXODUS_DB_USER", "root")
DB_PASSWORD = os.environ.get("EXODUS_DB_PASSWORD", "")
DB_NAME = os.environ.get("EXODUS_DB_NAME", "sistema_contable")

DB_CONFIG = {
    "host": DB_HOST,
    "port": DB_PORT,
    "user": DB_USER,
    "password": DB_PASSWORD,
    "database": DB_NAME,
    "charset": "utf8mb4",
}

DEBUG = _booleano("EXODUS_DEBUG", False)
HOST = os.environ.get("EXODUS_HOST", "127.0.0.1")
PORT = int(os.environ.get("EXODUS_PORT", "5000"))
DEMO = _booleano("EXODUS_DEMO", True)

# Correo saliente para colillas de nómina. Si no hay HOST, el módulo avisa
# al usuario en lugar de intentar enviar. La configuración se resuelve en
# smtp_config() para poder releer el .env sin reiniciar la aplicación.

def _valor_env(nombre, archivo, defecto=""):
    """Resuelve una variable: Windows manda, salvo que venga del propio .env.

    Si el valor se cargó desde .env en el arranque, se prefiere el contenido
    actual del archivo para que una corrección se aplique sin reiniciar.
    """
    if nombre in _ENV_ARCHIVO or nombre not in os.environ:
        return archivo.get(nombre, os.environ.get(nombre, defecto))
    return os.environ.get(nombre, defecto)


def smtp_config():
    """Configuración SMTP actual, releyendo el archivo .env en cada llamada."""
    archivo = _leer_env()

    def entero(nombre, defecto):
        try:
            return int(_valor_env(nombre, archivo, str(defecto)))
        except (TypeError, ValueError):
            return defecto

    host = _valor_env("EXODUS_SMTP_HOST", archivo).strip()
    usuario = _valor_env("EXODUS_SMTP_USER", archivo).strip()
    # Gmail muestra la contraseña de aplicación en grupos de 4 caracteres; se
    # acepta con o sin espacios (o saltos de línea) para evitar errores al copiarla.
    clave = re.sub(r"\s+", "", _valor_env("EXODUS_SMTP_PASSWORD", archivo))
    remitente = _valor_env("EXODUS_SMTP_FROM", archivo).strip() or usuario
    return {
        "host": host,
        "port": entero("EXODUS_SMTP_PORT", 587),
        "user": usuario,
        "password": clave,
        "from": remitente,
        "security": _valor_env("EXODUS_SMTP_SECURITY", archivo, "starttls").strip().lower(),
        "timeout": entero("EXODUS_SMTP_TIMEOUT", 15),
    }


# Instantánea al arrancar; el envío de correo usa smtp_config() para releer .env.
SMTP_CONFIG = smtp_config()
