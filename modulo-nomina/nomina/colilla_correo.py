"""Envío de colillas de pago por correo electrónico.

La configuración SMTP se lee desde variables de entorno (ver ``config.py``).
Si no hay servidor configurado, el módulo devuelve un mensaje claro en vez de
intentar una conexión. Cada correo incluye el detalle en HTML y la colilla en
PDF como archivo adjunto.
"""

import io
import re
import smtplib
from email.message import EmailMessage
from email.utils import formataddr

from flask import render_template
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from config import smtp_config
from . import servicio

CORREO_VALIDO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PASSWORD_GMAIL = re.compile(r"^[A-Za-z]{16}$")
MODOS_SEGURIDAD = {"starttls", "ssl", "none"}


def _dinero(valor):
    try:
        return f"${float(valor or 0):,.2f}"
    except (TypeError, ValueError):
        return "$0.00"


def _nombre_detalle(detalle):
    return (detalle.get("empleado") or "").strip() or f"Empleado {detalle.get('id_empleado')}"


def _correo_detalle(detalle):
    return str(detalle.get("email") or "").strip()


def _motivo_error(error):
    """Traduce errores SMTP a mensajes accionables para el usuario."""
    if isinstance(error, smtplib.SMTPAuthenticationError):
        return (
            "Gmail rechazó el usuario o la contraseña de aplicación. "
            "Activa la verificación en dos pasos y genera una nueva contraseña "
            "de aplicación desde https://myaccount.google.com/apppasswords."
        )
    if isinstance(error, smtplib.SMTPServerDisconnected):
        return (
            "Gmail cerró la conexión al autenticar. Revisa que el correo y la "
            "contraseña de aplicación sean correctos y que la verificación en "
            "dos pasos esté activa."
        )
    if isinstance(error, (smtplib.SMTPConnectError, TimeoutError, OSError)):
        return f"No se pudo conectar con el servidor de correo: {error}"
    return str(error)


def _validar_config():
    cfg = smtp_config()
    if not cfg["host"]:
        raise ValueError(
            "El correo no está configurado. Define EXODUS_SMTP_HOST (y, si aplica, "
            "EXODUS_SMTP_USER, EXODUS_SMTP_PASSWORD y EXODUS_SMTP_FROM)."
        )
    if cfg["security"] not in MODOS_SEGURIDAD:
        raise ValueError(
            "EXODUS_SMTP_SECURITY debe ser 'starttls', 'ssl' o 'none'."
        )
    if not cfg["from"]:
        raise ValueError(
            "Define EXODUS_SMTP_FROM o EXODUS_SMTP_USER para el remitente."
        )
    if cfg["user"] and not cfg["password"]:
        raise ValueError(
            "Falta la contraseña de aplicación de Gmail. Escríbela en el "
            "archivo .env del proyecto (línea EXODUS_SMTP_PASSWORD)."
        )
    if cfg["user"] and "gmail" in cfg["host"].lower():
        clave = cfg["password"]
        if len(clave) != 16 or not PASSWORD_GMAIL.match(clave):
            raise ValueError(
                "La contraseña de aplicación de Gmail no es válida. Debe tener "
                "16 letras (a-z) sin tildes ni otros caracteres. Genera una "
                "nueva en https://myaccount.google.com/apppasswords y "
                "escríbela con configurar_gmail.bat."
            )


def _conectar_smtp():
    cfg = smtp_config()
    if cfg["security"] == "ssl":
        cliente = smtplib.SMTP_SSL(
            cfg["host"], cfg["port"], timeout=cfg["timeout"]
        )
    else:
        cliente = smtplib.SMTP(
            cfg["host"], cfg["port"], timeout=cfg["timeout"]
        )

    cliente.ehlo()
    if cfg["security"] == "starttls":
        cliente.starttls()
        cliente.ehlo()
    if cfg["user"]:
        cliente.login(cfg["user"], cfg["password"])
    return cliente


def _conceptos_por_tipo(detalle, tipo):
    return [
        linea for linea in (detalle.get("conceptos") or [])
        if linea.get("tipo") == tipo
    ]


def _tabla(datos, anchos, resaltar_ultima=False):
    tabla = Table(datos, colWidths=anchos, hAlign="LEFT")
    estilo = [
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#FFFFFF")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#34495E")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9E0E8")),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if resaltar_ultima:
        estilo += [
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#ECF1F5")),
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ]
    tabla.setStyle(TableStyle(estilo))
    return tabla


def _construir_pdf(periodo, detalle):
    """Devuelve un PDF en memoria con la colilla del empleado."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=42,
        rightMargin=42,
        topMargin=40,
        bottomMargin=40,
        title=f"Colilla de pago - {_nombre_detalle(detalle)}",
    )
    estilos = getSampleStyleSheet()
    elementos = [
        Paragraph("<b>EXODUS Contable</b>", estilos["Title"]),
        Paragraph("Comprobante de pago de nómina", estilos["Normal"]),
        Spacer(1, 10),
    ]

    cabecera = [
        ["Periodo", str(periodo.get("nombre") or "")],
        ["Fechas", f"{periodo.get('fecha_inicio')} a {periodo.get('fecha_fin')}"],
        ["Empleado", _nombre_detalle(detalle)],
        ["Documento", str(detalle.get("documento") or "")],
        ["Cargo", str(detalle.get("cargo") or "—")],
        ["Días laborados", str(detalle.get("dias_laborados") or "")],
    ]
    elementos.append(_tabla(cabecera, [120, 340]))
    elementos.append(Spacer(1, 12))

    resumen = [
        ["Salario base", "Auxilio transporte", "IBC", "Horas extra"],
        [
            _dinero(detalle.get("salario_base")),
            _dinero(detalle.get("auxilio_transporte")),
            _dinero(detalle.get("ibc")),
            _dinero(detalle.get("total_horas_extra")),
        ],
    ]
    elementos.append(_tabla(resumen, [115, 115, 115, 115], resaltar_ultima=True))
    elementos.append(Spacer(1, 14))

    def filas_conceptos(tipo):
        return [
            [str(linea.get("nombre") or ""), _dinero(linea.get("valor"))]
            for linea in _conceptos_por_tipo(detalle, tipo)
        ]

    devengados = [["Concepto", "Valor"]] + filas_conceptos("DEVENGADO") + [
        ["Total devengado", _dinero(detalle.get("total_devengado"))]
    ]
    elementos.append(Paragraph("<b>Devengado</b>", estilos["Heading3"]))
    elementos.append(_tabla(devengados, [340, 120], resaltar_ultima=True))
    elementos.append(Spacer(1, 10))

    filas_deducciones = filas_conceptos("DEDUCCION")
    deducciones = [["Concepto", "Valor"]] + filas_deducciones
    if filas_deducciones:
        deducciones.append(["Total deducciones", _dinero(detalle.get("total_deducciones"))])
    else:
        deducciones.append(["Sin deducciones.", ""])
    elementos.append(Paragraph("<b>Deducciones</b>", estilos["Heading3"]))
    elementos.append(_tabla(deducciones, [340, 120], resaltar_ultima=True))
    elementos.append(Spacer(1, 10))

    elementos.append(_tabla(
        [["NETO A PAGAR", _dinero(detalle.get("neto_pagar"))]],
        [340, 120],
        resaltar_ultima=True,
    ))

    patronales = filas_conceptos("APORTE_PATRONAL") + filas_conceptos("PROVISION")
    if patronales:
        elementos.append(Spacer(1, 14))
        elementos.append(
            Paragraph("<b>Aportes del empleador y provisiones</b>", estilos["Heading3"])
        )
        filas = [["Concepto", "Valor"]] + patronales + [[
            "Total costo patronal",
            _dinero(float(detalle.get("total_aportes") or 0) + float(detalle.get("total_provisiones") or 0)),
        ]]
        elementos.append(_tabla(filas, [340, 120], resaltar_ultima=True))

    elementos.append(Spacer(1, 36))
    firmas = [[
        "______________________________", "______________________________"
    ], ["Firma del empleador", "Firma del empleado"]]
    elementos.append(_tabla(firmas, [230, 230]))

    doc.build(elementos)
    buffer.seek(0)
    return buffer


def _construir_mensaje(periodo, detalle, destinatario):
    asunto = f"Colilla de pago - {periodo.get('nombre') or 'Nómina'}"
    cuerpo_html = render_template(
        "nomina/colilla_email.html", periodo=periodo, detalle=detalle
    )
    cuerpo_texto = (
        f"Colilla de pago - {periodo.get('nombre') or 'Nómina'}\n"
        f"Empleado: {_nombre_detalle(detalle)}\n"
        f"Periodo: {periodo.get('fecha_inicio')} a {periodo.get('fecha_fin')}\n"
        f"Total devengado: {_dinero(detalle.get('total_devengado'))}\n"
        f"Deducciones: {_dinero(detalle.get('total_deducciones'))}\n"
        f"Neto a pagar: {_dinero(detalle.get('neto_pagar'))}\n\n"
        "El detalle completo y el PDF de la colilla están adjuntos a este correo."
    )

    mensaje = EmailMessage()
    mensaje["Subject"] = asunto
    mensaje["From"] = formataddr(("EXODUS Contable", smtp_config()["from"]))
    mensaje["To"] = destinatario
    mensaje.set_content(cuerpo_texto)
    mensaje.add_alternative(cuerpo_html, subtype="html")

    documento = str(detalle.get("documento") or detalle.get("id_empleado") or "empleado")
    documento = re.sub(r"[^A-Za-z0-9_-]+", "_", documento)
    periodo_id = str(periodo.get("id_periodo") or "periodo")
    mensaje.add_attachment(
        _construir_pdf(periodo, detalle).getvalue(),
        maintype="application",
        subtype="pdf",
        filename=f"colilla_{documento}_{periodo_id}.pdf",
    )
    return mensaje


def _enviar_uno(periodo, detalle):
    destinatario = _correo_detalle(detalle)
    if not destinatario:
        raise ValueError("El empleado no tiene correo electrónico registrado.")
    if not CORREO_VALIDO.match(destinatario):
        raise ValueError(f"Correo electrónico no válido: {destinatario}")

    mensaje = _construir_mensaje(periodo, detalle, destinatario)
    with _conectar_smtp() as cliente:
        cliente.send_message(mensaje)
    return destinatario


def enviar_colillas_periodo(id_periodo, id_empleado=None):
    """Envía la colilla de un empleado o de todo el periodo.

    Devuelve un resumen con correos enviados y errores por empleado para que
    un fallo individual no detenga el resto del periodo.
    """
    periodo = servicio.obtener_periodo(id_periodo)
    if not periodo:
        raise ValueError("Periodo no encontrado.")

    if id_empleado is not None:
        try:
            id_empleado = int(id_empleado)
        except (TypeError, ValueError):
            raise ValueError("id_empleado no válido.")
        detalles = [
            d for d in periodo["detalles"]
            if int(d["id_empleado"]) == id_empleado
        ]
        if not detalles:
            raise ValueError("El empleado no hace parte de este periodo.")
    else:
        detalles = periodo["detalles"]

    if not detalles:
        raise ValueError("El periodo no tiene empleados para enviar colillas.")

    _validar_config()

    enviados = []
    errores = []
    for detalle in detalles:
        nombre = _nombre_detalle(detalle)
        try:
            destinatario = _enviar_uno(periodo, detalle)
            enviados.append({
                "id_empleado": detalle.get("id_empleado"),
                "empleado": nombre,
                "email": destinatario,
            })
        except Exception as error:  # un empleado no bloquea a los demás
            errores.append({
                "id_empleado": detalle.get("id_empleado"),
                "empleado": nombre,
                "email": _correo_detalle(detalle),
                "motivo": _motivo_error(error),
            })

    return {
        "id_periodo": periodo.get("id_periodo"),
        "periodo": periodo.get("nombre"),
        "total": len(detalles),
        "enviados": enviados,
        "errores": errores,
    }
