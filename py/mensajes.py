"""Operaciones persistentes para conversaciones compartidas."""

import math
from datetime import datetime, timezone
from threading import RLock
from uuid import uuid4

import almacenamiento
from cuentas.cuenta_gestion import fn_obtener_perfil
from contratos.contrato_gestion import (
    fn_aplicar_confirmacion_finalizacion_chat,
    fn_preparar_contrato,
)
from contratos.contrato_historial import fn_historial_contratos
from contratos.contrato_modelo import Contrato
from especialistas import buscar_especialista


MAX_LONGITUD_MENSAJE = 2000
MAX_LONGITUD_PROPUESTA = 4000
MAX_LONGITUD_CONDICIONES = 2000
MAX_LONGITUD_LUGAR = 300
MAX_LONGITUD_RESPUESTA = 500
PREFIJO_ID_DEMO = "worknet-cargar-demo-"
_LOCK = RLock()


class ConflictoNegociacionError(ValueError):
    """La propuesta no es vigente o no corresponde al turno actual."""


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
            if "propuesta_id" in registro:
                mensaje["propuesta_id"] = registro["propuesta_id"]
            if "servicio_id" in registro:
                mensaje["servicio_id"] = registro["servicio_id"]
            if "rol_confirmacion" in registro:
                mensaje["rol_confirmacion"] = registro["rol_confirmacion"]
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
    rol = "especialista" if es_especialista else "cliente"
    propuestas = conversacion.get("propuestas", [])
    propuesta_actual = next(
        (
            propuesta
            for propuesta in reversed(propuestas)
            if propuesta.get("estado") in ("enviada", "contraoferta")
        ),
        None,
    )
    hay_mensaje_cliente = _cliente_envio_mensaje(
        conversacion,
        registros,
    )
    puede_enviar_propuesta = (
        es_especialista
        and conversacion.get("especialista_cuenta_id") is not None
        and len(participantes) == 2
        and hay_mensaje_cliente
        and (
            propuesta_actual is None
            or (
                propuesta_actual.get("estado") == "contraoferta"
                and propuesta_actual.get("autor_rol") == "cliente"
            )
        )
    )
    puede_aceptar = propuesta_actual is not None and (
        (
            not es_especialista
            and propuesta_actual.get("estado") == "enviada"
            and propuesta_actual.get("autor_rol") == "especialista"
        )
        or (
            es_especialista
            and propuesta_actual.get("estado") == "contraoferta"
            and propuesta_actual.get("autor_rol") == "cliente"
        )
    )
    puede_contraofertar = (
        not es_especialista
        and propuesta_actual is not None
        and propuesta_actual.get("estado") == "enviada"
        and propuesta_actual.get("autor_rol") == "especialista"
    )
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
        "propuestas": propuestas,
        "propuesta_actual": propuesta_actual,
        "especialista_id": conversacion.get("especialista_id"),
        "es_especialista": es_especialista,
        "es_demo": conversacion.get("especialista_cuenta_id") is None,
        "precio_propuesto": conversacion.get("precio_propuesto"),
        "puede_proponer_precio": puede_enviar_propuesta,
        "puede_aceptar_precio": puede_aceptar,
        "puede_enviar_propuesta": puede_enviar_propuesta,
        "puede_aceptar_propuesta": puede_aceptar,
        "puede_contraofertar": puede_contraofertar,
        "puede_aceptar_contraoferta": (
            puede_aceptar
            and propuesta_actual.get("estado") == "contraoferta"
        ),
        "mi_rol": rol,
        "precio_acordado": conversacion.get("precio_acordado"),
        "puede_contratar": False,
        "contrato_id": conversacion.get("contrato_id"),
        "contrato_ids": conversacion.get(
            "contrato_ids",
            [conversacion["contrato_id"]]
            if conversacion.get("contrato_id") is not None
            else [],
        ),
        "propuesta_aceptada_id": conversacion.get("propuesta_aceptada_id"),
    }


def _cliente_envio_mensaje(conversacion, registros):
    cliente_id = conversacion.get("cliente_id")
    conversacion_id = conversacion.get("conversacion_id")
    return any(
        registro.get("tipo") == "mensaje"
        and registro.get("conversacion_id") == conversacion_id
        and registro.get("remitente_id") == cliente_id
        and registro.get("tipo_mensaje", "mensaje") == "mensaje"
        for registro in registros
    )


def _buscar_conversacion(cuenta_id, conversacion_id, registros):
    if (
        not isinstance(conversacion_id, str)
        or not conversacion_id.strip()
        or len(conversacion_id) > 200
    ):
        raise ValueError("Selecciona una conversación válida.")
    conversacion = _conversacion_por_id(conversacion_id, registros)
    if conversacion is None:
        raise LookupError("No se encontró la conversación.")
    if not _es_participante(conversacion, cuenta_id):
        raise PermissionError("No participas en esta conversación.")
    return conversacion


def _rol_en_conversacion(conversacion, cuenta_id):
    if conversacion.get("cliente_id") == cuenta_id:
        return "cliente"
    if (
        conversacion.get("especialista_cuenta_id") is not None
        and conversacion.get("especialista_cuenta_id") == cuenta_id
    ):
        return "especialista"
    raise PermissionError("No te corresponde realizar esta acción.")


def _validar_texto(datos, campo, maximo, requerido=False):
    valor = datos.get(campo, "")
    if not isinstance(valor, str):
        raise ValueError(f"El campo {campo} debe ser texto.")
    valor = valor.strip()
    if requerido and not valor:
        raise ValueError(f"El campo {campo} no puede estar vacío.")
    if len(valor) > maximo:
        raise ValueError(f"El campo {campo} supera el máximo permitido.")
    return valor


def _validar_precio(precio):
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
    return precio


def _validar_terminos_propuesta(datos):
    if not isinstance(datos, dict):
        raise ValueError("El cuerpo debe ser un objeto JSON válido.")
    servicio = _validar_texto(datos, "servicio", 160, requerido=True)
    alcance = _validar_texto(
        datos,
        "alcance",
        MAX_LONGITUD_PROPUESTA,
        requerido=True,
    )
    precio = _validar_precio(datos.get("precio"))
    fecha = _validar_texto(datos, "fecha", 10, requerido=True)
    try:
        datetime.strptime(fecha, "%Y-%m-%d")
    except ValueError as error:
        raise ValueError("La fecha debe tener formato AAAA-MM-DD.") from error
    return {
        "servicio": servicio,
        "alcance": alcance,
        "precio": precio,
        "fecha": fecha or None,
        "lugar": _validar_texto(
            datos,
            "lugar",
            MAX_LONGITUD_LUGAR,
            requerido=True,
        ),
        "condiciones": _validar_texto(
            datos,
            "condiciones",
            MAX_LONGITUD_CONDICIONES,
        ),
    }


def _propuesta_actual(conversacion):
    return next(
        (
            propuesta
            for propuesta in reversed(conversacion.get("propuestas", []))
            if propuesta.get("estado") in ("enviada", "contraoferta")
        ),
        None,
    )


def _id_ciclo_negociacion(propuestas, indice):
    propuesta = propuestas[indice]
    if propuesta.get("negociacion_id"):
        return propuesta["negociacion_id"]
    inicio = next(
        (
            anterior + 1
            for anterior in range(indice - 1, -1, -1)
            if propuestas[anterior].get("estado") == "aceptada"
        ),
        0,
    )
    return f"legado-{propuestas[inicio].get('id', inicio)}"


def _ronda_siguiente(propuestas, negociacion_id):
    rondas = sum(
        1
        for indice, propuesta in enumerate(propuestas)
        if _id_ciclo_negociacion(propuestas, indice) == negociacion_id
    )
    return rondas + 1


def _agregar_evento_propuesta(
    registros,
    conversacion_id,
    cuenta_id,
    tipo,
    propuesta,
    texto,
):
    registros.append({
        "tipo": "mensaje",
        "tipo_mensaje": tipo,
        "id": uuid4().hex,
        "conversacion_id": conversacion_id,
        "remitente_id": cuenta_id,
        "propuesta_id": propuesta["id"],
        "texto": texto,
        "fecha": propuesta["fecha_creacion"],
    })


def _validar_negociacion_activa(conversacion, rol, registros):
    if rol != "especialista":
        raise PermissionError("Solo el especialista puede enviar una propuesta.")
    if (
        conversacion.get("especialista_cuenta_id") is None
        or len(conversacion.get("participantes", [])) != 2
    ):
        raise PermissionError(
            "Este especialista no tiene una cuenta vinculada para negociar."
        )
    if not _cliente_envio_mensaje(conversacion, registros):
        raise ConflictoNegociacionError(
            "El cliente debe enviar un mensaje antes de iniciar la negociación."
        )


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


def enviar_propuesta(cuenta_id, conversacion_id, datos):
    terminos = _validar_terminos_propuesta(datos)
    with _LOCK:
        registros = almacenamiento.cargar("mensajes")
        conversacion = _buscar_conversacion(
            cuenta_id,
            conversacion_id,
            registros,
        )
        rol = _rol_en_conversacion(conversacion, cuenta_id)
        _validar_negociacion_activa(conversacion, rol, registros)
        propuesta_actual = _propuesta_actual(conversacion)
        if propuesta_actual is not None:
            if (
                propuesta_actual.get("estado") != "contraoferta"
                or propuesta_actual.get("autor_rol") != "cliente"
            ):
                raise ConflictoNegociacionError(
                    "Debes esperar una respuesta a la propuesta vigente."
                )
            propuesta_actual["estado"] = "reemplazada"

        propuestas = conversacion.setdefault("propuestas", [])
        if propuesta_actual is None:
            negociacion_id = uuid4().hex
        else:
            indice_actual = propuestas.index(propuesta_actual)
            negociacion_id = _id_ciclo_negociacion(
                propuestas,
                indice_actual,
            )
        propuesta = {
            "id": uuid4().hex,
            "conversacion_id": conversacion_id,
            "negociacion_id": negociacion_id,
            "ronda": _ronda_siguiente(propuestas, negociacion_id),
            "tipo": "propuesta",
            "estado": "enviada",
            "autor_id": cuenta_id,
            "autor_rol": "especialista",
            **terminos,
            "mensaje": "",
            "fecha_creacion": _fecha_actual(),
            "fecha_aceptacion": None,
        }
        propuestas.append(propuesta)
        _agregar_evento_propuesta(
            registros,
            conversacion_id,
            cuenta_id,
            "propuesta_servicio",
            propuesta,
            f"El especialista envió la propuesta {propuesta['ronda']}.",
        )
        almacenamiento.guardar("mensajes", registros)
        return _conversacion_para_cuenta(conversacion, cuenta_id, registros)


def contraofertar_propuesta(
    cuenta_id,
    conversacion_id,
    propuesta_id,
    datos,
):
    if not isinstance(datos, dict):
        raise ValueError("El cuerpo debe ser un objeto JSON válido.")
    mensaje = _validar_texto(
        datos,
        "mensaje",
        MAX_LONGITUD_RESPUESTA,
        requerido=True,
    )
    precio_presente = "precio" in datos
    condiciones_presentes = "condiciones" in datos
    if not precio_presente and not condiciones_presentes:
        raise ValueError("Indica un precio o nuevas condiciones.")
    precio = (
        _validar_precio(datos.get("precio"))
        if precio_presente
        else None
    )
    condiciones = (
        _validar_texto(datos, "condiciones", MAX_LONGITUD_CONDICIONES)
        if condiciones_presentes
        else None
    )
    if condiciones_presentes and not condiciones and not precio_presente:
        raise ValueError("Indica un precio o nuevas condiciones.")

    with _LOCK:
        registros = almacenamiento.cargar("mensajes")
        conversacion = _buscar_conversacion(
            cuenta_id,
            conversacion_id,
            registros,
        )
        rol = _rol_en_conversacion(conversacion, cuenta_id)
        if rol != "cliente":
            raise PermissionError("Solo el cliente puede enviar una contraoferta.")
        vigente = _propuesta_actual(conversacion)
        if vigente is None or vigente.get("id") != propuesta_id:
            raise ConflictoNegociacionError(
                "La propuesta ya no está vigente."
            )
        if (
            vigente.get("estado") != "enviada"
            or vigente.get("autor_rol") != "especialista"
        ):
            raise ConflictoNegociacionError(
                "Solo puedes contraofertar una propuesta del especialista."
            )

        vigente["estado"] = "reemplazada"
        propuestas = conversacion.setdefault("propuestas", [])
        contraoferta = {
            **{
                campo: vigente.get(campo)
                for campo in (
                    "servicio",
                    "alcance",
                    "precio",
                    "fecha",
                    "lugar",
                    "condiciones",
                )
            },
            "id": uuid4().hex,
            "conversacion_id": conversacion_id,
            "negociacion_id": (
                vigente.get("negociacion_id")
                or _id_ciclo_negociacion(
                    propuestas,
                    propuestas.index(vigente),
                )
            ),
            "tipo": "contraoferta",
            "estado": "contraoferta",
            "autor_id": cuenta_id,
            "autor_rol": "cliente",
            "mensaje": mensaje,
            "fecha_creacion": _fecha_actual(),
            "fecha_aceptacion": None,
        }
        contraoferta["ronda"] = _ronda_siguiente(
            propuestas,
            contraoferta["negociacion_id"],
        )
        if precio is not None:
            contraoferta["precio"] = precio
        if condiciones is not None:
            contraoferta["condiciones"] = condiciones
        propuestas.append(contraoferta)
        _agregar_evento_propuesta(
            registros,
            conversacion_id,
            cuenta_id,
            "contraoferta",
            contraoferta,
            f"El cliente envió una contraoferta: {mensaje}",
        )
        almacenamiento.guardar("mensajes", registros)
        return _conversacion_para_cuenta(conversacion, cuenta_id, registros)


def aceptar_propuesta(cuenta_id, conversacion_id, propuesta_id):
    with _LOCK:
        registros = almacenamiento.cargar("mensajes")
        conversacion = _buscar_conversacion(
            cuenta_id,
            conversacion_id,
            registros,
        )
        rol = _rol_en_conversacion(conversacion, cuenta_id)
        vigente = _propuesta_actual(conversacion)
        if vigente is None or vigente.get("id") != propuesta_id:
            encontrada = any(
                propuesta.get("id") == propuesta_id
                for propuesta in conversacion.get("propuestas", [])
            )
            if encontrada:
                raise ConflictoNegociacionError(
                    "La propuesta ya no está vigente."
                )
            raise LookupError("No se encontró la propuesta.")
        if (
            rol == "cliente"
            and vigente.get("estado") == "enviada"
            and vigente.get("autor_rol") == "especialista"
        ):
            pass
        elif (
            rol == "especialista"
            and vigente.get("estado") == "contraoferta"
            and vigente.get("autor_rol") == "cliente"
        ):
            pass
        elif vigente.get("autor_rol") == rol:
            raise PermissionError("Debes aceptar una propuesta de la otra parte.")
        else:
            raise ConflictoNegociacionError(
                "No te corresponde responder a esta propuesta."
            )

        fecha_aceptacion = _fecha_actual()
        vigente["estado"] = "aceptada"
        vigente["fecha_aceptacion"] = fecha_aceptacion
        conversacion["propuesta_aceptada_id"] = vigente["id"]
        conversacion["precio_acordado"] = vigente["precio"]
        conversacion["acuerdo_confirmado_por"] = cuenta_id
        contrato = fn_preparar_contrato(
            conversacion.get("cliente_nombre", "Cliente"),
            conversacion.get("nombre", "Especialista"),
            vigente["servicio"],
            vigente["precio"],
            vigente["alcance"],
            p_cliente_id=conversacion["cliente_id"],
            p_fecha_acordada=vigente.get("fecha"),
            p_estado="pendiente",
            p_especialista_id=conversacion.get("especialista_id"),
            p_origen="chat",
            p_conversacion_id=conversacion_id,
            p_propuesta_id=vigente["id"],
            p_fecha_aceptacion=fecha_aceptacion,
            p_lugar=vigente.get("lugar", ""),
            p_condiciones=vigente.get("condiciones", ""),
        )
        contratos = fn_historial_contratos()
        contratos.append(contrato)
        contrato_ids = conversacion.setdefault("contrato_ids", [])
        if (
            conversacion.get("contrato_id") is not None
            and conversacion["contrato_id"] not in contrato_ids
        ):
            contrato_ids.append(conversacion["contrato_id"])
        contrato_ids.append(contrato.id)
        conversacion["contrato_id"] = contrato.id
        _agregar_evento_propuesta(
            registros,
            conversacion_id,
            cuenta_id,
            "propuesta_aceptada",
            vigente,
            f"Se aceptó la propuesta {vigente['ronda']}.",
        )
        almacenamiento.guardar_varios({
            "contratos": [item.a_diccionario() for item in contratos],
            "mensajes": registros,
        })
        return {
            "conversacion": _conversacion_para_cuenta(
                conversacion,
                cuenta_id,
                registros,
            ),
            "servicio": contrato.a_diccionario(),
        }


def confirmar_finalizacion_servicio(cuenta_id, servicio_id):
    with _LOCK:
        contratos_datos = almacenamiento.cargar("contratos")
        registros = almacenamiento.cargar("mensajes")
        dato_contrato = next(
            (
                dato
                for dato in contratos_datos
                if dato.get("id") == servicio_id
            ),
            None,
        )
        if dato_contrato is None:
            raise LookupError("No se encontró el servicio.")
        contrato = Contrato.desde_diccionario(dato_contrato)
        if (
            contrato.origen != "chat"
            or not contrato.conversacion_id
        ):
            raise ConflictoNegociacionError(
                "La confirmación solo corresponde a servicios del chat."
            )
        conversacion = _buscar_conversacion(
            cuenta_id,
            contrato.conversacion_id,
            registros,
        )
        rol = _rol_en_conversacion(conversacion, cuenta_id)
        if (
            contrato.cliente_id != conversacion.get("cliente_id")
            or contrato.especialista_id != conversacion.get("especialista_id")
        ):
            raise ConflictoNegociacionError(
                "El servicio no corresponde a esta conversación."
            )
        fecha = _fecha_actual()
        fn_aplicar_confirmacion_finalizacion_chat(
            contrato,
            rol,
            cuenta_id,
            fecha,
            conversacion.get("propuestas", []),
        )
        texto = (
            "El cliente confirmó la finalización del servicio."
            if rol == "cliente"
            else "El especialista confirmó la finalización del servicio."
        )
        registros.append({
            "tipo": "mensaje",
            "tipo_mensaje": "confirmacion_finalizacion",
            "id": uuid4().hex,
            "conversacion_id": contrato.conversacion_id,
            "remitente_id": cuenta_id,
            "servicio_id": contrato.id,
            "rol_confirmacion": rol,
            "texto": texto,
            "fecha": fecha,
        })
        contratos_datos = [
            contrato.a_diccionario()
            if dato.get("id") == servicio_id
            else dato
            for dato in contratos_datos
        ]
        almacenamiento.guardar_varios({
            "contratos": contratos_datos,
            "mensajes": registros,
        })
        resultado = contrato.a_diccionario()
        resultado["mi_rol"] = rol
        return resultado


def consultar_historial_propuestas(conversacion_id):
    registros = almacenamiento.cargar("mensajes")
    conversacion = _conversacion_por_id(conversacion_id, registros)
    if conversacion is None:
        raise LookupError("No se encontró la conversación.")
    return [
        dict(propuesta)
        for propuesta in conversacion.get("propuestas", [])
    ]


def _crear_registro_conversacion(
    cuenta_id,
    especialista_id,
    especialista,
    perfil_cliente,
    demo_id=None,
):
    especialista_cuenta_id = especialista.get("_cuenta_id")
    participantes = [cuenta_id]
    if especialista_cuenta_id is not None:
        participantes.append(especialista_cuenta_id)
    perfil_especialista = especialista.get("perfil")
    if not isinstance(perfil_especialista, dict):
        perfil_especialista = {}
    conversacion = {
        "tipo": "conversacion",
        "conversacion_id": uuid4().hex,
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
    if demo_id is not None:
        conversacion["demo_id"] = demo_id
    return conversacion


def _validar_ids_conversaciones_demo(demo_ids):
    if not isinstance(demo_ids, (list, tuple, set)):
        raise ValueError("Los identificadores demo deben ser una colección.")
    if not demo_ids or any(
        not isinstance(identificador, str)
        or not identificador.startswith(PREFIJO_ID_DEMO)
        or len(identificador) > 100
        for identificador in demo_ids
    ):
        raise ValueError("Los identificadores de conversación demo no son válidos.")
    return set(demo_ids)


def iniciar_conversacion_demo(cuenta_id, especialista_id, demo_id):
    identificadores = _validar_ids_conversaciones_demo([demo_id])
    if type(especialista_id) is not int or especialista_id <= 0:
        raise ValueError("Selecciona un especialista válido.")
    especialista = buscar_especialista(especialista_id)
    if especialista is None:
        raise LookupError("El especialista seleccionado no está disponible.")
    especialista_cuenta_id = especialista.get("_cuenta_id")
    if especialista_cuenta_id is None or especialista_cuenta_id == cuenta_id:
        raise PermissionError(
            "La conversación demo requiere dos cuentas distintas."
        )

    perfil_cliente = fn_obtener_perfil(cuenta_id)
    if perfil_cliente.get("accountType") != "client":
        raise PermissionError("Solo un cliente puede contactar a un especialista.")

    with _LOCK:
        registros = almacenamiento.cargar("mensajes")
        conversaciones_demo = [
            registro
            for registro in registros
            if registro.get("tipo") == "conversacion"
            and registro.get("demo_id") in identificadores
        ]
        if len(conversaciones_demo) > 1:
            raise ValueError("Hay conversaciones demo duplicadas.")
        if conversaciones_demo:
            conversacion = conversaciones_demo[0]
            if (
                conversacion.get("cliente_id") != cuenta_id
                or conversacion.get("especialista_id") != especialista_id
                or conversacion.get("especialista_cuenta_id")
                != especialista_cuenta_id
            ):
                raise ValueError(
                    "La conversación demo ya está vinculada a otras cuentas."
                )
        else:
            conversacion = _crear_registro_conversacion(
                cuenta_id,
                especialista_id,
                especialista,
                perfil_cliente,
                next(iter(identificadores)),
            )
            registros.append(conversacion)
            almacenamiento.guardar("mensajes", registros)

        return _conversacion_para_cuenta(
            conversacion,
            cuenta_id,
            registros,
        )


def consultar_conversaciones_demo(demo_ids):
    identificadores = _validar_ids_conversaciones_demo(demo_ids)
    with _LOCK:
        registros = almacenamiento.cargar("mensajes")
        return [
            {
                "id": registro["conversacion_id"],
                "demo_id": registro["demo_id"],
            }
            for registro in registros
            if registro.get("tipo") == "conversacion"
            and registro.get("demo_id") in identificadores
            and isinstance(registro.get("conversacion_id"), str)
        ]


def eliminar_conversaciones_demo(demo_ids):
    identificadores = _validar_ids_conversaciones_demo(demo_ids)
    with _LOCK:
        registros = almacenamiento.cargar("mensajes")
        ids_conversacion = {
            registro["conversacion_id"]
            for registro in registros
            if registro.get("tipo") == "conversacion"
            and registro.get("demo_id") in identificadores
            and isinstance(registro.get("conversacion_id"), str)
        }
        if not ids_conversacion:
            return 0

        restantes = [
            registro
            for registro in registros
            if not (
                registro.get("tipo") == "conversacion"
                and registro.get("demo_id") in identificadores
            )
            and not (
                registro.get("tipo") == "mensaje"
                and registro.get("conversacion_id") in ids_conversacion
            )
        ]
        almacenamiento.guardar("mensajes", restantes)
        return len(ids_conversacion)


def iniciar_conversacion(cuenta_id, especialista_id):
    if type(especialista_id) is not int or especialista_id <= 0:
        raise ValueError("Selecciona un especialista válido.")
    especialista = buscar_especialista(especialista_id)
    if especialista is None:
        raise LookupError("El especialista seleccionado no está disponible.")

    especialista_cuenta_id = especialista.get("_cuenta_id")
    if especialista_cuenta_id == cuenta_id:
        raise ValueError("No puedes iniciar una conversación contigo mismo.")

    perfil_cliente = fn_obtener_perfil(cuenta_id)
    if perfil_cliente.get("accountType") != "client":
        raise PermissionError("Solo un cliente puede contactar a un especialista.")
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
            conversacion = _crear_registro_conversacion(
                cuenta_id,
                especialista_id,
                especialista,
                perfil_cliente,
            )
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
        contrato_ids = conversacion.setdefault("contrato_ids", [])
        if contrato_id not in contrato_ids:
            contrato_ids.append(contrato_id)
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
        if mensaje.get("tipo_mensaje") == "confirmacion_finalizacion":
            raise PermissionError(
                "Los eventos de confirmación de servicio no se pueden eliminar."
            )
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
