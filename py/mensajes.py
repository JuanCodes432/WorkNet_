"""Operaciones persistentes para conversaciones compartidas."""

import math
from datetime import datetime, timezone
from threading import RLock
from uuid import uuid4

import almacenamiento
from cuentas.cuenta_gestion import fn_obtener_perfil
from especialistas import buscar_especialista


MAX_LONGITUD_MENSAJE = 2000
_LOCK = RLock()


def _fecha_actual():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _conversacion_por_id(conversacion_id, registros):
    return next(
        (
            registro
            for registro in registros
            if registro.get("tipo") == "conversacion"
            and registro.get("conversacion_id") == conversacion_id
        ),
        None,
    )


def _es_participante(conversacion, cuenta_id):
    participantes = conversacion.get("participantes")
    if isinstance(participantes, list):
        return cuenta_id in participantes
    return conversacion.get("cuenta_id") == cuenta_id


def _mensajes_de_conversacion(conversacion, cuenta_id, registros):
    mensajes = []
    for registro in registros:
        if (
            registro.get("tipo") != "mensaje"
            or registro.get("conversacion_id")
            != conversacion.get("conversacion_id")
        ):
            continue
        if "remitente_id" in registro:
            mensaje = {
                "id": registro["id"],
                "tipo": registro.get("tipo_mensaje", "mensaje"),
                "de": "yo" if registro["remitente_id"] == cuenta_id else "otro",
                "texto": registro["texto"],
                "fecha": registro["fecha"],
            }
            if "precio" in registro:
                mensaje["precio"] = registro["precio"]
        elif registro.get("cuenta_id") == cuenta_id:
            mensaje = {
                "id": registro["id"],
                "tipo": registro.get("tipo_mensaje", "mensaje"),
                "de": registro.get("de", "otro"),
                "texto": registro["texto"],
                "fecha": registro["fecha"],
            }
        else:
            continue
        mensajes.append(mensaje)
    mensajes.sort(key=lambda mensaje: mensaje["fecha"])
    return mensajes


def _conversacion_para_cuenta(conversacion, cuenta_id, registros):
    es_especialista = (
        conversacion.get("especialista_cuenta_id") == cuenta_id
        and conversacion.get("especialista_cuenta_id") is not None
    )
    foto_cliente = conversacion.get("cliente_foto", "")
    if es_especialista and type(conversacion.get("cliente_id")) is int:
        try:
            perfil_cliente = fn_obtener_perfil(conversacion["cliente_id"])
        except LookupError:
            pass
        else:
            foto_cliente = perfil_cliente.get("photoUrl") or foto_cliente
    mensajes = _mensajes_de_conversacion(conversacion, cuenta_id, registros)
    ultima_fecha = mensajes[-1]["fecha"] if mensajes else conversacion["inicio"]
    participantes = conversacion.get("participantes", [])
    propuesta_pendiente = conversacion.get("precio_propuesto") is not None
    return {
        "id": conversacion["conversacion_id"],
        "nombre": (
            conversacion.get("cliente_nombre", "Cliente")
            if es_especialista
            else conversacion["nombre"]
        ),
        "oficio": "Cliente" if es_especialista else conversacion["oficio"],
        "ubicacion": (
            conversacion.get("cliente_ciudad", "")
            if es_especialista
            else conversacion["ubicacion"]
        ),
        "foto": (
            foto_cliente
            if es_especialista
            else conversacion.get("foto", "")
        ),
        "inicio": conversacion["inicio"],
        "tiempo": ultima_fecha,
        "mensajes": mensajes,
        "especialista_id": conversacion.get("especialista_id"),
        "es_especialista": es_especialista,
        "precio_propuesto": conversacion.get("precio_propuesto"),
        "puede_proponer_precio": (
            len(participantes) == 2
            and conversacion.get("precio_acordado") is None
            and conversacion.get("contrato_id") is None
        ),
        "puede_aceptar_precio": (
            propuesta_pendiente
            and conversacion.get("propuesto_por") != cuenta_id
            and len(participantes) == 2
        ),
        "precio_acordado": conversacion.get("precio_acordado"),
        "puede_contratar": (
            not es_especialista
            and conversacion.get("cliente_id") == cuenta_id
            and conversacion.get("precio_acordado") is not None
            and conversacion.get("contrato_id") is None
        ),
        "contrato_id": conversacion.get("contrato_id"),
    }


def consultar_mensajes(cuenta_id):
    registros = almacenamiento.cargar("mensajes")
    conversaciones = [
        _conversacion_para_cuenta(registro, cuenta_id, registros)
        for registro in registros
        if registro.get("tipo") == "conversacion"
        and _es_participante(registro, cuenta_id)
    ]
    conversaciones.sort(
        key=lambda conversacion: conversacion["tiempo"],
        reverse=True,
    )
    return conversaciones


def iniciar_conversacion(cuenta_id, especialista_id):
    if type(especialista_id) is not int or especialista_id <= 0:
        raise ValueError("Selecciona un especialista válido.")
    especialista = buscar_especialista(especialista_id)
    if especialista is None:
        raise LookupError("El especialista seleccionado no está disponible.")

    especialista_cuenta_id = especialista.get("_cuenta_id")
    if especialista_cuenta_id is None:
        raise ValueError(
            "Este especialista aún no tiene una cuenta para recibir mensajes."
        )
    if especialista_cuenta_id == cuenta_id:
        raise ValueError("No puedes iniciar una conversación contigo mismo.")

    perfil_cliente = fn_obtener_perfil(cuenta_id)
    with _LOCK:
        registros = almacenamiento.cargar("mensajes")
        existente = next(
            (
                registro
                for registro in registros
                if registro.get("tipo") == "conversacion"
                and registro.get("cliente_id") == cuenta_id
                and registro.get("especialista_id") == especialista_id
            ),
            None,
        )
        if existente is None:
            conversacion_id = uuid4().hex
            participantes = [cuenta_id]
            if especialista_cuenta_id is not None:
                participantes.append(especialista_cuenta_id)
            perfil_especialista = especialista.get("perfil")
            if not isinstance(perfil_especialista, dict):
                    perfil_especialista = {}
            conversacion = {
                "tipo": "conversacion",
                "conversacion_id": conversacion_id,
                "participantes": participantes,
                "cliente_id": cuenta_id,
                "cliente_nombre": perfil_cliente["name"],
                "cliente_ciudad": perfil_cliente.get("city", ""),
                "cliente_foto": perfil_cliente.get("photoUrl", ""),
                "especialista_cuenta_id": especialista_cuenta_id,
                "especialista_id": especialista_id,
                "nombre": especialista["nombre"],
                "oficio": especialista["profesion"],
                "ubicacion": especialista["ciudad"],
                "foto": especialista.get("foto")
                or perfil_especialista.get("photoUrl", ""),
                "inicio": _fecha_actual(),
                "precio_propuesto": None,
                "propuesto_por": None,
                "precio_acordado": None,
                "contrato_id": None,
            }
            registros.append(conversacion)
            almacenamiento.guardar("mensajes", registros)
        else:
            conversacion = existente
        return _conversacion_para_cuenta(conversacion, cuenta_id, registros)


def enviar_mensaje(cuenta_id, conversacion_id, texto):
    if (
        not isinstance(conversacion_id, str)
        or not conversacion_id.strip()
        or len(conversacion_id) > 200
    ):
        raise ValueError("Selecciona una conversación válida.")
    if (
        not isinstance(texto, str)
        or not texto.strip()
        or len(texto) > MAX_LONGITUD_MENSAJE
    ):
        raise ValueError(
            "El mensaje debe tener entre 1 y "
            f"{MAX_LONGITUD_MENSAJE} caracteres."
        )

    with _LOCK:
        registros = almacenamiento.cargar("mensajes")
        conversacion = _conversacion_por_id(conversacion_id, registros)
        if conversacion is None or not _es_participante(conversacion, cuenta_id):
            raise LookupError("No se encontró la conversación.")

        mensaje = {
            "tipo": "mensaje",
            "id": uuid4().hex,
            "conversacion_id": conversacion_id,
            "remitente_id": cuenta_id,
            "texto": texto.strip(),
            "fecha": _fecha_actual(),
        }
        registros.append(mensaje)
        almacenamiento.guardar("mensajes", registros)
        return {
            "id": mensaje["id"],
            "tipo": "mensaje",
            "de": "yo",
            "texto": mensaje["texto"],
            "fecha": mensaje["fecha"],
        }


def proponer_precio(cuenta_id, conversacion_id, precio):
    if isinstance(precio, bool) or not isinstance(precio, (int, float)):
        raise ValueError("El precio debe ser un número mayor que cero.")
    try:
        precio_valido = math.isfinite(precio) and precio > 0
    except OverflowError:
        precio_valido = False
    if not precio_valido:
        raise ValueError("El precio debe ser un número mayor que cero.")
    precio = round(precio, 2)
    if precio <= 0:
        raise ValueError("El precio debe ser de al menos un centavo.")

    with _LOCK:
        registros = almacenamiento.cargar("mensajes")
        conversacion = _conversacion_por_id(conversacion_id, registros)
        if conversacion is None or not _es_participante(conversacion, cuenta_id):
            raise LookupError("No se encontró la conversación.")
        if len(conversacion.get("participantes", [])) != 2:
            raise ValueError("Este especialista no puede aceptar acuerdos en el chat.")
        if conversacion.get("contrato_id") is not None:
            raise ValueError("Ya existe un contrato para esta conversación.")

        conversacion["precio_propuesto"] = precio
        conversacion["propuesto_por"] = cuenta_id
        conversacion["precio_acordado"] = None
        conversacion["acuerdo_confirmado_por"] = None
        mensaje = {
            "tipo": "mensaje",
            "tipo_mensaje": "propuesta_precio",
            "id": uuid4().hex,
            "conversacion_id": conversacion_id,
            "remitente_id": cuenta_id,
            "precio": precio,
            "texto": f"Propuso un precio de ${precio:,.2f} COP.",
            "fecha": _fecha_actual(),
        }
        registros.append(mensaje)
        almacenamiento.guardar("mensajes", registros)
        return _conversacion_para_cuenta(conversacion, cuenta_id, registros)


def aceptar_precio(cuenta_id, conversacion_id):
    with _LOCK:
        registros = almacenamiento.cargar("mensajes")
        conversacion = _conversacion_por_id(conversacion_id, registros)
        if conversacion is None or not _es_participante(conversacion, cuenta_id):
            raise LookupError("No se encontró la conversación.")
        if conversacion.get("precio_propuesto") is None:
            raise ValueError("No hay un precio pendiente de aceptación.")
        if conversacion.get("propuesto_por") == cuenta_id:
            raise ValueError("La otra persona debe aceptar el precio propuesto.")
        if conversacion.get("contrato_id") is not None:
            raise ValueError("Ya existe un contrato para esta conversación.")

        conversacion["precio_acordado"] = conversacion["precio_propuesto"]
        conversacion["acuerdo_confirmado_por"] = cuenta_id
        precio = conversacion["precio_acordado"]
        mensaje = {
            "tipo": "mensaje",
            "tipo_mensaje": "precio_acordado",
            "id": uuid4().hex,
            "conversacion_id": conversacion_id,
            "remitente_id": cuenta_id,
            "precio": precio,
            "texto": f"Aceptó el precio acordado de ${precio:,.2f} COP.",
            "fecha": _fecha_actual(),
        }
        registros.append(mensaje)
        almacenamiento.guardar("mensajes", registros)
        return _conversacion_para_cuenta(conversacion, cuenta_id, registros)


def consultar_acuerdo_para_contrato(cuenta_id, conversacion_id):
    registros = almacenamiento.cargar("mensajes")
    conversacion = _conversacion_por_id(conversacion_id, registros)
    if (
        conversacion is None
        or conversacion.get("cliente_id") != cuenta_id
        or conversacion.get("precio_acordado") is None
        or conversacion.get("especialista_cuenta_id") is None
    ):
        raise LookupError("El precio debe ser acordado en el chat antes de contratar.")
    if conversacion.get("contrato_id") is not None:
        raise ValueError("Ya existe un contrato para esta conversación.")
    return conversacion


def marcar_contrato_creado(conversacion_id, contrato_id):
    with _LOCK:
        registros = almacenamiento.cargar("mensajes")
        conversacion = _conversacion_por_id(conversacion_id, registros)
        if conversacion is None:
            raise LookupError("No se encontró la conversación.")
        conversacion["contrato_id"] = contrato_id
        almacenamiento.guardar("mensajes", registros)


def eliminar_mensaje(cuenta_id, mensaje_id):
    with _LOCK:
        registros = almacenamiento.cargar("mensajes")
        mensaje = next(
            (
                registro
                for registro in registros
                if registro.get("tipo") == "mensaje"
                and registro.get("id") == mensaje_id
            ),
            None,
        )
        if mensaje is None:
            raise LookupError("No se encontró el mensaje.")
        remitente_id = mensaje.get("remitente_id")
        if remitente_id is not None:
            es_remitente = remitente_id == cuenta_id
        else:
            es_remitente = (
                mensaje.get("cuenta_id") == cuenta_id
                and mensaje.get("de") == "yo"
            )
        if not es_remitente:
            raise PermissionError(
                "Solo puedes eliminar para todos los mensajes que enviaste."
            )

        registros.remove(mensaje)
        almacenamiento.guardar("mensajes", registros)
