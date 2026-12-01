"""Endpoints HTTP para la interfaz de mensajes."""

from flask import Blueprint, jsonify, request, session

from mensajes import (
    ConflictoNegociacionError,
    aceptar_propuesta as fn_aceptar_propuesta,
    contraofertar_propuesta as fn_contraofertar_propuesta,
    consultar_mensajes as fn_consultar_mensajes,
    eliminar_mensaje as fn_eliminar_mensaje,
    enviar_mensaje as fn_enviar_mensaje,
    enviar_propuesta as fn_enviar_propuesta,
    iniciar_conversacion as fn_iniciar_conversacion,
)


mensajes_bp = Blueprint("mensajes", __name__, url_prefix="/api/mensajes")
MAX_REQUEST_BYTES = 16 * 1024


def _cuenta_id_actual():
    cuenta_id = session.get("cuenta_id")
    return cuenta_id if type(cuenta_id) is int else None


def _respuesta_sin_sesion():
    return jsonify({"error": "Inicia sesión para consultar tus mensajes."}), 401


def _leer_datos_json():
    if (
        request.mimetype != "application/json"
        or request.content_length is None
        or request.content_length <= 0
        or request.content_length > MAX_REQUEST_BYTES
    ):
        return None
    datos = request.get_json(silent=True)
    return datos if isinstance(datos, dict) else None


@mensajes_bp.after_request
def no_guardar_respuestas_de_mensajes(respuesta):
    respuesta.headers["Cache-Control"] = "no-store"
    return respuesta


@mensajes_bp.get("")
def consultar_mensajes():
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _respuesta_sin_sesion()

    return jsonify(fn_consultar_mensajes(cuenta_id))


@mensajes_bp.post("/iniciar")
def iniciar_conversacion():
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _respuesta_sin_sesion()
    datos = _leer_datos_json()
    if datos is None:
        return jsonify({"error": "El cuerpo debe ser un objeto JSON válido."}), 400
    try:
        conversacion = fn_iniciar_conversacion(
            cuenta_id,
            datos.get("especialista_id"),
        )
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except LookupError as error:
        return jsonify({"error": str(error)}), 404
    return jsonify(conversacion), 201


@mensajes_bp.post("")
def enviar_mensaje():
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _respuesta_sin_sesion()

    if (
        request.content_length is None
        or request.content_length <= 0
        or request.content_length > MAX_REQUEST_BYTES
    ):
        return jsonify({"error": "El cuerpo debe tener entre 1 byte y 16 KB."}), 400

    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({"error": "El cuerpo debe ser un objeto JSON válido."}), 400

    try:
        mensaje = fn_enviar_mensaje(
            cuenta_id,
            datos.get("conversacion_id"),
            datos.get("texto"),
        )
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except LookupError as error:
        return jsonify({"error": str(error)}), 404
    return jsonify(mensaje), 201


@mensajes_bp.post("/<string:conversacion_id>/precio")
def negociar_precio(conversacion_id):
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _respuesta_sin_sesion()
    if not conversacion_id.strip():
        return jsonify({"error": "Selecciona una conversación válida."}), 400
    if (
        request.content_length is None
        or request.content_length <= 0
        or request.content_length > MAX_REQUEST_BYTES
    ):
        return jsonify({"error": "El cuerpo debe tener entre 1 byte y 16 KB."}), 400
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({"error": "El cuerpo debe ser un objeto JSON válido."}), 400

    return jsonify({
        "error": (
            "Los acuerdos y servicios se crean mediante propuestas "
            "registradas en el chat."
        )
    }), 409


@mensajes_bp.post("/<string:conversacion_id>/propuestas")
def enviar_propuesta(conversacion_id):
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _respuesta_sin_sesion()
    datos = _leer_datos_json()
    if datos is None:
        return jsonify({"error": "El cuerpo debe ser un objeto JSON válido."}), 400
    try:
        conversacion = fn_enviar_propuesta(
            cuenta_id,
            conversacion_id,
            datos,
        )
    except ConflictoNegociacionError as error:
        return jsonify({"error": str(error)}), 409
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except LookupError as error:
        return jsonify({"error": str(error)}), 404
    return jsonify(conversacion), 201


@mensajes_bp.post(
    "/<string:conversacion_id>/propuestas/<string:propuesta_id>/contraoferta"
)
def contraofertar_propuesta(conversacion_id, propuesta_id):
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _respuesta_sin_sesion()
    datos = _leer_datos_json()
    if datos is None:
        return jsonify({"error": "El cuerpo debe ser un objeto JSON válido."}), 400
    try:
        conversacion = fn_contraofertar_propuesta(
            cuenta_id,
            conversacion_id,
            propuesta_id,
            datos,
        )
    except ConflictoNegociacionError as error:
        return jsonify({"error": str(error)}), 409
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except LookupError as error:
        return jsonify({"error": str(error)}), 404
    return jsonify(conversacion), 201


@mensajes_bp.post(
    "/<string:conversacion_id>/propuestas/<string:propuesta_id>/aceptar"
)
def aceptar_propuesta(conversacion_id, propuesta_id):
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _respuesta_sin_sesion()
    try:
        resultado = fn_aceptar_propuesta(
            cuenta_id,
            conversacion_id,
            propuesta_id,
        )
    except ConflictoNegociacionError as error:
        return jsonify({"error": str(error)}), 409
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except LookupError as error:
        return jsonify({"error": str(error)}), 404
    return jsonify(resultado), 201


@mensajes_bp.delete("/<string:mensaje_id>")
def eliminar_mensaje(mensaje_id):
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _respuesta_sin_sesion()

    try:
        fn_eliminar_mensaje(cuenta_id, mensaje_id)
    except LookupError as error:
        return jsonify({"error": str(error)}), 404
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403
    return "", 204
