"""Guarda la configuración de Gmail en el archivo .env del proyecto.

La contraseña se escribe una sola vez y queda disponible para cualquier forma
de iniciar la aplicación (PowerShell, CMD o el .bat). El archivo .env está
ignorado por git, así que no se sube al repositorio.
"""

import getpass
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
RUTA = os.path.join(BASE, ".env")
PASSWORD_GMAIL = re.compile(r"^[A-Za-z]{16}$")
DEFECTO = {
    "EXODUS_SMTP_HOST": "smtp.gmail.com",
    "EXODUS_SMTP_PORT": "587",
    "EXODUS_SMTP_USER": "drfffgtt@gmail.com",
    "EXODUS_SMTP_FROM": "drfffgtt@gmail.com",
    "EXODUS_SMTP_SECURITY": "starttls",
    "EXODUS_SMTP_TIMEOUT": "15",
    "EXODUS_SMTP_PASSWORD": "",
}


def _leer_actual():
    datos = {}
    if os.path.exists(RUTA):
        with open(RUTA, encoding="utf-8") as archivo:
            for linea in archivo:
                linea = linea.strip()
                if linea and not linea.startswith("#") and "=" in linea:
                    clave, valor = linea.split("=", 1)
                    datos[clave.strip()] = valor.strip()
    return datos


def main():
    actual = _leer_actual()
    correo_actual = actual.get("EXODUS_SMTP_USER") or DEFECTO["EXODUS_SMTP_USER"]

    print("Configuración de Gmail para enviar colillas")
    print("------------------------------------------")
    correo = input(f"Correo de Gmail [{correo_actual}]: ").strip() or correo_actual
    clave = getpass.getpass(
        "Contraseña de aplicación (Enter para conservar la actual): "
    )
    clave = re.sub(r"\s+", "", clave)

    if not clave:
        clave = actual.get("EXODUS_SMTP_PASSWORD", "")
    if not clave:
        print("No se guardó: falta la contraseña de aplicación.")
        return 1
    if not PASSWORD_GMAIL.match(clave):
        print(
            "\nNo se guardó: la contraseña de aplicación debe tener 16 letras "
            "(a-z), sin tildes, espacios ni símbolos."
        )
        print("Genera una nueva en https://myaccount.google.com/apppasswords")
        return 1

    valores = dict(DEFECTO)
    valores.update(actual)
    valores["EXODUS_SMTP_USER"] = correo
    valores["EXODUS_SMTP_FROM"] = correo
    valores["EXODUS_SMTP_HOST"] = "smtp.gmail.com"
    valores["EXODUS_SMTP_PORT"] = "587"
    valores["EXODUS_SMTP_SECURITY"] = "starttls"
    valores["EXODUS_SMTP_PASSWORD"] = clave

    orden = [
        "EXODUS_SMTP_HOST",
        "EXODUS_SMTP_PORT",
        "EXODUS_SMTP_USER",
        "EXODUS_SMTP_FROM",
        "EXODUS_SMTP_SECURITY",
        "EXODUS_SMTP_TIMEOUT",
        "EXODUS_SMTP_PASSWORD",
    ]
    with open(RUTA, "w", encoding="utf-8", newline="\n") as archivo:
        for nombre in orden:
            archivo.write(f"{nombre}={valores.get(nombre, '')}\n")

    print(f"\nGuardado en: {RUTA}")
    print("Ya puedes iniciar la app normalmente; la configuración se carga sola.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
