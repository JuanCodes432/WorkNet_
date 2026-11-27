from flask import Blueprint, jsonify, request, session

import almacenamiento
from cuentas.cuenta_gestion import fn_obtener_perfil
from especialistas import buscar_especialista
from .resena_gestion import (
    fn_crear_resena,
    fn_eliminar_resena,
    fn_modificar_resena,
)
from .resena_modelo import Resena
from .resena_consulta import fn_consultar_resenas_especialista


resena_bp = Blueprint("resenas", __name__, url_prefix="/api/resenas")


def _cliente_actual():
    cuenta_id = session.get("cuenta_id")
    if type(cuenta_id) is not int:
        return None, (jsonify({"error": "Inicia sesión para continuar."}), 401)
    try:
        perfil = fn_obtener_perfil(cuenta_id)
    except LookupError as error:
        return None, (jsonify({"error": str(error)}), 401)
    if perfil.get("accountType") != "client":
        return None, (
            jsonify({"error": "Solo los clientes pueden publicar reseñas."}),
            403,
        )
    return perfil["name"], None


def _leer_datos_json():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return None
    return datos


def _error_datos_invalidos():
    return jsonify({"error": "El cuerpo debe ser un objeto JSON válido"}), 400


def _error_si_resena_no_es_del_cliente_actual(resena_id, cliente_actual):
    resena = next(
        (
            Resena.desde_diccionario(elemento)
            for elemento in almacenamiento.cargar("resenas")
            if elemento.get("id") == resena_id
        ),
        None,
    )
    if resena is not None and resena.cliente != cliente_actual:
        return jsonify(
            {"error": "Solo puedes modificar o eliminar tu propia reseña"}
        ), 403
    return None


@resena_bp.get("")
def consultar_resenas():
    especialista_id = request.args.get("especialista_id")
    if especialista_id is not None:
        try:
            especialista = buscar_especialista(int(especialista_id))
        except ValueError:
            return jsonify({"error": "Indica un especialista válido"}), 400
        if especialista is None:
            return jsonify({"error": "No se encontró el perfil profesional"}), 404
        nombre_especialista = especialista["nombre"]
    else:
        nombre_especialista = request.args.get("especialista", "").strip()
    if not nombre_especialista:
        return jsonify(
            {"error": "Indica el especialista que quieres consultar"}
        ), 400

    try:
        resenas = fn_consultar_resenas_especialista(nombre_especialista)
        return jsonify([resena.a_diccionario() for resena in resenas])
    except ValueError as error:
        return jsonify({"error": str(error)}), 400


@resena_bp.post("")
def crear_resena():
    datos = _leer_datos_json()
    if datos is None:
        return _error_datos_invalidos()

    cliente_actual, error_sesion = _cliente_actual()
    if error_sesion is not None:
        return error_sesion

    try:
        resena = fn_crear_resena(
            datos.get("contrato_id"),
            cliente_actual,
            datos.get("calificacion"),
            datos.get("comentario"),
        )
        return jsonify(resena.a_diccionario()), 201
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except LookupError as error:
        return jsonify({"error": str(error)}), 404


@resena_bp.patch("/<int:resena_id>")
def modificar_resena(resena_id):
    datos = _leer_datos_json()
    if datos is None:
        return _error_datos_invalidos()

    cliente_actual, error_sesion = _cliente_actual()
    if error_sesion is not None:
        return error_sesion
    error_autoria = _error_si_resena_no_es_del_cliente_actual(
        resena_id,
        cliente_actual,
    )
    if error_autoria is not None:
        return error_autoria

    try:
        resena = fn_modificar_resena(
            resena_id,
            cliente_actual,
            p_calificacion=datos.get("calificacion"),
            p_comentario=datos.get("comentario"),
        )
        return jsonify(resena.a_diccionario())
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except LookupError as error:
        return jsonify({"error": str(error)}), 404


@resena_bp.delete("/<int:resena_id>")
def eliminar_resena(resena_id):
    cliente_actual, error_sesion = _cliente_actual()
    if error_sesion is not None:
        return error_sesion
    error_autoria = _error_si_resena_no_es_del_cliente_actual(
        resena_id,
        cliente_actual,
    )
    if error_autoria is not None:
        return error_autoria

    try:
        fn_eliminar_resena(resena_id, cliente_actual)
        return jsonify({"mensaje": "Reseña eliminada"})
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except LookupError as error:
        return jsonify({"error": str(error)}), 404
