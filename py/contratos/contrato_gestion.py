import math
from datetime import datetime

import almacenamiento
from .contrato_consulta import fn_consultar_contrato
from .contrato_historial import fn_historial_contratos
from .contrato_modelo import Contrato


TRANSICIONES_PERMITIDAS = {
    "pendiente": {"activo", "rechazado", "cancelado"},
    "activo": {"completado", "cancelado"},
}


class ConflictoEstadoError(ValueError):
    """La operación no coincide con el estado actual del servicio."""


def _fn_validar_nombre(p_nombre, p_campo):
    if not isinstance(p_nombre, str) or not p_nombre.strip():
        raise ValueError(f"{p_campo} no puede estar vacío")


def _fn_validar_precio(p_precio):
    if isinstance(p_precio, bool) or not isinstance(p_precio, (int, float)):
        raise ValueError("El precio debe ser un número mayor que cero")
    if isinstance(p_precio, float) and not math.isfinite(p_precio):
        raise ValueError("El precio debe ser un número mayor que cero")
    if p_precio <= 0:
        raise ValueError("El precio debe ser un número mayor que cero")


def _fn_validar_fecha_acordada(p_fecha):
    if p_fecha is None or p_fecha == "":
        return None
    if not isinstance(p_fecha, str):
        raise ValueError("La fecha acordada debe tener formato AAAA-MM-DD")
    try:
        datetime.strptime(p_fecha, "%Y-%m-%d")
    except ValueError as error:
        raise ValueError(
            "La fecha acordada debe tener formato AAAA-MM-DD"
        ) from error
    return p_fecha


def _fn_fecha_actual():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _fn_guardar_contratos(contratos):
    almacenamiento.guardar(
        "contratos",
        [contrato.a_diccionario() for contrato in contratos],
    )


def fn_preparar_contrato(
    p_cliente,
    p_especialista,
    p_servicio,
    p_precio,
    p_descripcion="",
    p_cliente_id=None,
    p_fecha_acordada=None,
    p_estado="activo",
    p_especialista_id=None,
    p_origen="anterior",
    p_conversacion_id=None,
    p_propuesta_id=None,
    p_fecha_aceptacion=None,
    p_fecha_finalizacion=None,
    p_lugar="",
    p_condiciones="",
    p_informe=None,
):
    _fn_validar_nombre(p_cliente, "El cliente")
    _fn_validar_nombre(p_especialista, "El especialista")
    _fn_validar_nombre(p_servicio, "El servicio")
    _fn_validar_precio(p_precio)
    if not isinstance(p_descripcion, str):
        raise ValueError("La descripción debe ser texto")
    if p_cliente_id is not None and (
        isinstance(p_cliente_id, bool)
        or not isinstance(p_cliente_id, int)
        or p_cliente_id <= 0
    ):
        raise ValueError("El identificador del cliente no es válido")
    if p_estado not in ("pendiente", "activo"):
        raise ValueError("El estado inicial del contrato no es válido")
    if p_origen not in ("chat", "anterior", "demo"):
        raise ValueError("El origen del contrato no es válido")
    fecha_acordada = _fn_validar_fecha_acordada(p_fecha_acordada)

    return Contrato(
        almacenamiento.siguiente_id("contrato"),
        p_cliente,
        p_especialista,
        p_servicio,
        p_precio,
        p_descripcion,
        p_estado,
        p_cliente_id=p_cliente_id,
        p_fecha_acordada=fecha_acordada,
        p_especialista_id=p_especialista_id,
        p_origen=p_origen,
        p_conversacion_id=p_conversacion_id,
        p_propuesta_id=p_propuesta_id,
        p_fecha_aceptacion=p_fecha_aceptacion,
        p_fecha_finalizacion=p_fecha_finalizacion,
        p_lugar=p_lugar,
        p_condiciones=p_condiciones,
        p_informe=p_informe,
    )


def fn_crear_contrato(
    p_cliente,
    p_especialista,
    p_servicio,
    p_precio,
    p_descripcion="",
    p_cliente_id=None,
    p_fecha_acordada=None,
    p_estado="activo",
    p_especialista_id=None,
    p_origen="anterior",
    p_conversacion_id=None,
    p_propuesta_id=None,
    p_fecha_aceptacion=None,
    p_fecha_finalizacion=None,
    p_lugar="",
    p_condiciones="",
    p_informe=None,
):
    contrato = fn_preparar_contrato(
        p_cliente,
        p_especialista,
        p_servicio,
        p_precio,
        p_descripcion,
        p_cliente_id,
        p_fecha_acordada,
        p_estado,
        p_especialista_id,
        p_origen,
        p_conversacion_id,
        p_propuesta_id,
        p_fecha_aceptacion,
        p_fecha_finalizacion,
        p_lugar,
        p_condiciones,
        p_informe,
    )
    contratos = fn_historial_contratos()
    contratos.append(contrato)
    _fn_guardar_contratos(contratos)
    return contrato


def fn_modificar_contrato(
    p_contrato_id,
    p_cliente=None,
    p_especialista=None,
    p_servicio=None,
    p_precio=None,
    p_descripcion=None,
):
    contrato = fn_consultar_contrato(p_contrato_id)
    if getattr(contrato, "origen", "anterior") == "chat":
        raise ConflictoEstadoError(
            "Los términos de un servicio acordado en el chat no se pueden editar."
        )
    if contrato.estado == "eliminado":
        raise LookupError("No se puede modificar un contrato eliminado")
    if all(
        valor is None
        for valor in (
            p_cliente,
            p_especialista,
            p_servicio,
            p_precio,
            p_descripcion,
        )
    ):
        raise ValueError("Debe indicar al menos un dato para modificar")

    if p_cliente is not None:
        _fn_validar_nombre(p_cliente, "El campo cliente")
        contrato.cliente = p_cliente
    if p_especialista is not None:
        _fn_validar_nombre(p_especialista, "El campo especialista")
        contrato.especialista = p_especialista
    if p_servicio is not None:
        _fn_validar_nombre(p_servicio, "El campo servicio")
        contrato.servicio = p_servicio
    if p_precio is not None:
        _fn_validar_precio(p_precio)
        contrato.precio = p_precio
    if p_descripcion is not None:
        if not isinstance(p_descripcion, str):
            raise ValueError("La descripción debe ser texto")
        contrato.descripcion = p_descripcion

    contrato.fecha_actualizacion = _fn_fecha_actual()
    contratos = fn_historial_contratos()
    _fn_guardar_contratos(
        [contrato if item.id == contrato.id else item for item in contratos]
    )
    return contrato


def fn_cambiar_estado_contrato(p_contrato_id, p_estado):
    contrato = fn_consultar_contrato(p_contrato_id)
    if getattr(contrato, "origen", "anterior") == "chat":
        raise ConflictoEstadoError(
            "Los servicios acordados en el chat solo se completan desde su flujo."
        )
    if contrato.estado == "eliminado":
        raise ValueError("No se puede cambiar el estado de un contrato eliminado")
    if not isinstance(p_estado, str):
        raise ValueError("El estado solicitado no es válido")

    estados_permitidos = TRANSICIONES_PERMITIDAS.get(contrato.estado, set())
    if p_estado not in estados_permitidos:
        raise ValueError(
            f"No se permite la transición de '{contrato.estado}' a '{p_estado}'"
        )

    contrato.estado = p_estado
    contrato.fecha_actualizacion = _fn_fecha_actual()
    contratos = fn_historial_contratos()
    _fn_guardar_contratos(
        [contrato if item.id == contrato.id else item for item in contratos]
    )
    return contrato


def fn_eliminar_contrato(p_contrato_id):
    contrato = fn_consultar_contrato(p_contrato_id)
    if getattr(contrato, "origen", "anterior") == "chat":
        raise ConflictoEstadoError(
            "Los servicios acordados en el chat no se pueden eliminar."
        )
    if contrato.estado == "eliminado":
        raise LookupError("El contrato ya está eliminado")
    contrato.estado = "eliminado"
    contrato.fecha_actualizacion = _fn_fecha_actual()
    contratos = fn_historial_contratos()
    _fn_guardar_contratos(
        [contrato if item.id == contrato.id else item for item in contratos]
    )
    return contrato


def fn_completar_contrato_chat(p_contrato_id, p_informe):
    contrato = fn_consultar_contrato(p_contrato_id)
    if getattr(contrato, "origen", "anterior") != "chat":
        raise ConflictoEstadoError(
            "Este servicio no pertenece al flujo de negociación del chat."
        )
    if contrato.estado != "pendiente":
        raise ConflictoEstadoError(
            "Solo se puede completar un servicio que esté pendiente."
        )
    if not isinstance(p_informe, dict):
        raise ValueError("El informe del servicio no es válido.")

    contrato.estado = "completado"
    contrato.fecha_finalizacion = (
        p_informe.get("fecha_finalizacion") or _fn_fecha_actual()
    )
    contrato.fecha_actualizacion = contrato.fecha_finalizacion
    contrato.informe = p_informe
    contratos = fn_historial_contratos()
    _fn_guardar_contratos(
        [contrato if item.id == contrato.id else item for item in contratos]
    )
    return contrato


def fn_aplicar_confirmacion_finalizacion_chat(
    p_contrato,
    p_rol,
    p_cuenta_id,
    p_fecha,
    p_negociacion,
):
    if getattr(p_contrato, "origen", "anterior") != "chat":
        raise ConflictoEstadoError(
            "La confirmación solo corresponde a servicios acordados en el chat."
        )
    if p_contrato.estado != "pendiente":
        raise ConflictoEstadoError(
            "Solo se puede confirmar un servicio chat pendiente."
        )
    if p_rol == "cliente":
        campo_por = "confirmacion_cliente_por"
        campo_fecha = "confirmacion_cliente_fecha"
        if p_contrato.cliente_id != p_cuenta_id:
            raise PermissionError("No puedes confirmar este servicio.")
    elif p_rol == "especialista":
        campo_por = "confirmacion_especialista_por"
        campo_fecha = "confirmacion_especialista_fecha"
    else:
        raise PermissionError("No puedes confirmar este servicio.")

    if getattr(p_contrato, campo_fecha, None) is not None:
        raise ConflictoEstadoError(
            "Ya confirmaste la finalización de este servicio."
        )

    setattr(p_contrato, campo_por, p_cuenta_id)
    setattr(p_contrato, campo_fecha, p_fecha)
    p_contrato.confirmaciones_legadas = False
    if (
        p_contrato.confirmacion_cliente_fecha is not None
        and p_contrato.confirmacion_especialista_fecha is not None
    ):
        informe = fn_generar_informe_chat(p_contrato, p_negociacion)
        informe.update({
            "fecha_confirmacion_cliente": (
                p_contrato.confirmacion_cliente_fecha
            ),
            "fecha_confirmacion_especialista": (
                p_contrato.confirmacion_especialista_fecha
            ),
            "confirmacion_cliente_por": p_contrato.confirmacion_cliente_por,
            "confirmacion_especialista_por": (
                p_contrato.confirmacion_especialista_por
            ),
            "fecha_finalizacion": p_fecha,
        })
        p_contrato.estado = "completado"
        p_contrato.fecha_finalizacion = p_fecha
        p_contrato.fecha_actualizacion = p_fecha
        p_contrato.informe = informe
    return p_contrato


def fn_generar_informe_chat(p_contrato, p_negociacion):
    if getattr(p_contrato, "origen", "anterior") != "chat":
        raise ConflictoEstadoError(
            "El informe solo corresponde a servicios acordados en el chat."
        )
    if not isinstance(p_negociacion, list):
        raise ValueError("El historial de negociación no es válido.")
    indice_aceptada = next(
        (
            indice
            for indice, elemento in enumerate(p_negociacion)
            if isinstance(elemento, dict)
            and elemento.get("id") == p_contrato.propuesta_id
            and elemento.get("estado") == "aceptada"
        ),
        None,
    )
    if indice_aceptada is None:
        raise ConflictoEstadoError(
            "No se encontró la propuesta aceptada del servicio."
        )

    propuesta = p_negociacion[indice_aceptada]
    negociacion_id = propuesta.get("negociacion_id")
    if negociacion_id is not None:
        negociacion = [
            elemento
            for elemento in p_negociacion
            if isinstance(elemento, dict)
            and elemento.get("negociacion_id") == negociacion_id
        ]
    else:
        inicio = next(
            (
                indice + 1
                for indice in range(indice_aceptada - 1, -1, -1)
                if isinstance(p_negociacion[indice], dict)
                and p_negociacion[indice].get("estado") == "aceptada"
            ),
            0,
        )
        negociacion = p_negociacion[inicio:indice_aceptada + 1]

    fecha_finalizacion = _fn_fecha_actual()
    return {
        "servicio_id": p_contrato.id,
        "cliente": p_contrato.cliente,
        "especialista": p_contrato.especialista,
        "servicio": p_contrato.servicio,
        "alcance": p_contrato.descripcion,
        "fecha": p_contrato.fecha_acordada,
        "lugar": p_contrato.lugar,
        "condiciones": p_contrato.condiciones,
        "precio": p_contrato.precio,
        "fecha_aceptacion": p_contrato.fecha_aceptacion,
        "fecha_confirmacion_cliente": (
            p_contrato.confirmacion_cliente_fecha
        ),
        "fecha_confirmacion_especialista": (
            p_contrato.confirmacion_especialista_fecha
        ),
        "confirmacion_cliente_por": p_contrato.confirmacion_cliente_por,
        "confirmacion_especialista_por": (
            p_contrato.confirmacion_especialista_por
        ),
        "fecha_finalizacion": fecha_finalizacion,
        "negociacion": negociacion,
        "nota": (
            "Este informe registra un acuerdo, no acredita pago "
            "ni reemplaza una factura."
        ),
    }


def fn_eliminar_servicio_demo_chat(p_contrato_id, p_conversacion_id):
    if not isinstance(p_conversacion_id, str) or not p_conversacion_id:
        raise ValueError("La conversación del servicio demo no es válida.")
    contrato = fn_consultar_contrato(p_contrato_id)
    if getattr(contrato, "origen", "anterior") != "chat":
        raise ConflictoEstadoError(
            "Solo se pueden retirar servicios demo del flujo de chat."
        )
    if contrato.conversacion_id != p_conversacion_id:
        raise ConflictoEstadoError(
            "La conversación no corresponde al servicio demo."
        )
    if contrato.estado == "eliminado" and contrato.informe is None:
        return contrato

    contrato.estado = "eliminado"
    contrato.informe = None
    contrato.fecha_actualizacion = _fn_fecha_actual()
    contratos = fn_historial_contratos()
    _fn_guardar_contratos(
        [contrato if item.id == contrato.id else item for item in contratos]
    )
    return contrato
