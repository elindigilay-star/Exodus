"""Gestión de terceros (clientes, proveedores y otros contrapartes).

Los terceros se usan en los comprobantes y en el libro auxiliar para saber
con quién se originó cada movimiento. La baja es lógica para no perder la
trazabilidad de los comprobantes ya contabilizados.
"""

from datetime import date, datetime

from database.connection import obtener_conexion

TIPOS_DOCUMENTO = ("CC", "NIT", "CE", "TI", "PA", "RC", "NU")


def _texto(valor, longitud, obligatorio=False, nombre="campo"):
    texto = " ".join(str(valor or "").split())
    if obligatorio and not texto:
        raise ValueError(f"El {nombre} es obligatorio.")
    if len(texto) > longitud:
        raise ValueError(f"El {nombre} no puede superar {longitud} caracteres.")
    return texto


def _bool(valor, defecto=True):
    if valor is None or valor == "":
        return defecto
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, (int, float)):
        return bool(valor)
    return str(valor).strip().lower() in ("1", "true", "si", "sí", "activo", "on")


def _serializar(fila):
    salida = {}
    for clave, valor in fila.items():
        if isinstance(valor, datetime):
            salida[clave] = valor.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(valor, date):
            salida[clave] = valor.strftime("%Y-%m-%d")
        elif isinstance(valor, bytes):
            salida[clave] = valor.decode("utf-8", errors="replace")
        else:
            salida[clave] = valor
    return salida


def _datos_tercero(datos):
    """Normaliza y valida los campos de un tercero para alta o edición."""
    if not isinstance(datos, dict):
        raise ValueError("Los datos del tercero no son válidos.")

    tipo = _texto(datos.get("tipo_documento"), 10, True, "tipo de documento").upper()
    if tipo not in TIPOS_DOCUMENTO:
        raise ValueError(
            "El tipo de documento debe ser uno de: " + ", ".join(TIPOS_DOCUMENTO) + "."
        )
    numero = _texto(datos.get("numero_documento"), 30, True, "número de documento")
    nombre = _texto(datos.get("nombre"), 180, True, "nombre")
    tercero = {
        "tipo_documento": tipo,
        "numero_documento": numero,
        "nombre": nombre,
        "direccion": _texto(datos.get("direccion"), 200),
        "ciudad": _texto(datos.get("ciudad"), 80),
        "email": _texto(datos.get("email"), 120),
        "telefono": _texto(datos.get("telefono"), 30),
    }
    if "activo" in datos:
        tercero["activo"] = 1 if _bool(datos.get("activo")) else 0
    return tercero


def listar_terceros(q=None, solo_activos=False, solo_inactivos=False, limite=300):
    """Devuelve terceros ordenados por nombre; ``q`` filtra por nombre o NIT."""
    conexion = obtener_conexion()
    try:
        with conexion.cursor() as cursor:
            sql = """
                SELECT id_tercero, tipo_documento, numero_documento, nombre,
                       direccion, ciudad, email, telefono, activo, creado_en
                FROM terceros
                WHERE 1 = 1
            """
            params = []
            if solo_activos:
                sql += " AND activo = 1"
            elif solo_inactivos:
                sql += " AND activo = 0"
            termino = (q or "").strip()
            if termino:
                sql += """ AND (nombre LIKE %s OR numero_documento LIKE %s
                                OR tipo_documento LIKE %s)"""
                patron = f"%{termino}%"
                params.extend([patron, patron, patron])
            sql += " ORDER BY activo DESC, nombre LIMIT %s"
            params.append(max(1, min(int(limite or 300), 1000)))
            cursor.execute(sql, params)
            return [_serializar(fila) for fila in cursor.fetchall()]
    finally:
        conexion.close()


def obtener_tercero(id_tercero):
    conexion = obtener_conexion()
    try:
        with conexion.cursor() as cursor:
            cursor.execute(
                """
                SELECT id_tercero, tipo_documento, numero_documento, nombre,
                       direccion, ciudad, email, telefono, activo, creado_en
                FROM terceros WHERE id_tercero = %s
                """,
                (id_tercero,),
            )
            fila = cursor.fetchone()
            return _serializar(fila) if fila else None
    finally:
        conexion.close()


def _validar_documento_unico(cursor, tipo, numero, id_excluido=None):
    cursor.execute(
        """
        SELECT id_tercero FROM terceros
        WHERE tipo_documento = %s AND numero_documento = %s
        """,
        (tipo, numero),
    )
    existe = cursor.fetchone()
    if existe and existe["id_tercero"] != id_excluido:
        raise ValueError("Ya existe un tercero con ese tipo y número de documento.")


def crear_tercero(datos):
    valores = _datos_tercero(datos)
    conexion = obtener_conexion()
    try:
        with conexion.cursor() as cursor:
            _validar_documento_unico(
                cursor, valores["tipo_documento"], valores["numero_documento"]
            )
            cursor.execute(
                """
                INSERT INTO terceros
                    (tipo_documento, numero_documento, nombre, direccion,
                     ciudad, email, telefono, activo)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    valores["tipo_documento"], valores["numero_documento"],
                    valores["nombre"], valores["direccion"], valores["ciudad"],
                    valores["email"], valores["telefono"], 1,
                ),
            )
            id_tercero = cursor.lastrowid
            conexion.commit()
            return id_tercero
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def actualizar_tercero(id_tercero, datos):
    valores = _datos_tercero(datos)
    conexion = obtener_conexion()
    try:
        with conexion.cursor() as cursor:
            cursor.execute(
                "SELECT id_tercero FROM terceros WHERE id_tercero = %s",
                (id_tercero,),
            )
            if not cursor.fetchone():
                raise ValueError("Tercero no encontrado.")
            _validar_documento_unico(
                cursor, valores["tipo_documento"], valores["numero_documento"],
                id_excluido=id_tercero,
            )
            campos = [
                "tipo_documento = %s", "numero_documento = %s", "nombre = %s",
                "direccion = %s", "ciudad = %s", "email = %s", "telefono = %s",
            ]
            params = [
                valores["tipo_documento"], valores["numero_documento"],
                valores["nombre"], valores["direccion"], valores["ciudad"],
                valores["email"], valores["telefono"],
            ]
            if "activo" in valores:
                campos.append("activo = %s")
                params.append(valores["activo"])
            params.append(id_tercero)
            cursor.execute(
                f"UPDATE terceros SET {', '.join(campos)} WHERE id_tercero = %s",
                params,
            )
            conexion.commit()
            return cursor.rowcount
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def desactivar_tercero(id_tercero):
    """Da de baja lógicamente un tercero sin borrar su historial contable."""
    conexion = obtener_conexion()
    try:
        with conexion.cursor() as cursor:
            cursor.execute(
                "UPDATE terceros SET activo = 0 WHERE id_tercero = %s AND activo = 1",
                (id_tercero,),
            )
            afectados = cursor.rowcount
            conexion.commit()
            return afectados
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def activar_tercero(id_tercero):
    conexion = obtener_conexion()
    try:
        with conexion.cursor() as cursor:
            cursor.execute(
                "UPDATE terceros SET activo = 1 WHERE id_tercero = %s AND activo = 0",
                (id_tercero,),
            )
            afectados = cursor.rowcount
            conexion.commit()
            return afectados
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()
