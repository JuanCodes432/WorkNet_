from flask import Blueprint, jsonify, request, session

import almacenamiento
from cuentas.cuenta_gestion import fn_obtener_perfil
from .resena_gestion import (
    fn_crear_resena,
    fn_eliminar_resena,
    fn_modificar_resena,
)
from .resena_modelo import Resena
from .resena_consulta import fn_consultar_resenas_especialista


resena_bp = Blueprint("resenas", __name__, url_prefix="/api/resenas")


def _cuenta_id_actual():
    cuenta_id = session.get("cuenta_id")
    return cuenta_id if type(cuenta_id) is int else None


def _perfil_actual():
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return None
    try:
        return fn_obtener_perfil(cuenta_id)
    except LookupError:
        session.clear()
        return None


def _cliente_actual():
    perfil = _perfil_actual()
    if perfil is None:
        return None
    return perfil.get("name")


def _leer_datos_json():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return None
    return datos


def _error_datos_invalidos():
    return jsonify({"error": "El cuerpo debe ser un objeto JSON válido"}), 400


def _error_si_resena_no_es_del_cliente_actual(resena_id):
    cliente_actual = _cliente_actual()
    if cliente_actual is None:
        return jsonify({"error": "Inicia sesión para continuar."}), 401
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
    especialista = request.args.get("especialista", "").strip()
    especialista_id = request.args.get("especialista_id", "").strip()
    if especialista_id:
        try:
            especialista_id = int(especialista_id)
        except ValueError:
            return jsonify({"error": "El especialista no es válido"}), 400
        especialista = next(
            (
                elemento.get("nombre")
                for elemento in almacenamiento.cargar("especialistas")
                if elemento.get("id") == especialista_id
            ),
            None,
        )
        if not especialista:
            return jsonify({"error": "No se encontró el especialista"}), 404

    if not especialista and not request.args:
        perfil = _perfil_actual()
        if perfil is None:
            return jsonify({"error": "Inicia sesión para continuar."}), 401
        cliente = perfil.get("name", "").strip()
        if not cliente:
            return jsonify({"error": "El perfil no tiene un nombre válido"}), 400
        resenas = [
            Resena.desde_diccionario(datos)
            for datos in almacenamiento.cargar("resenas")
            if datos.get("cliente") == cliente
        ]
        return jsonify([resena.a_diccionario() for resena in resenas])

    try:
        resenas = fn_consultar_resenas_especialista(especialista)
        return jsonify([resena.a_diccionario() for resena in resenas])
    except ValueError as error:
        return jsonify({"error": str(error)}), 400


@resena_bp.post("")
def crear_resena():
    datos = _leer_datos_json()
    if datos is None:
        return _error_datos_invalidos()
    cliente_actual = _cliente_actual()
    if cliente_actual is None:
        return jsonify({"error": "Inicia sesión para continuar."}), 401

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
    cliente_actual = _cliente_actual()
    if cliente_actual is None:
        return jsonify({"error": "Inicia sesión para continuar."}), 401

    error_autoria = _error_si_resena_no_es_del_cliente_actual(resena_id)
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
    cliente_actual = _cliente_actual()
    if cliente_actual is None:
        return jsonify({"error": "Inicia sesión para continuar."}), 401

    error_autoria = _error_si_resena_no_es_del_cliente_actual(resena_id)
    if error_autoria is not None:
        return error_autoria

    try:
        fn_eliminar_resena(resena_id, cliente_actual)
        return jsonify({"mensaje": "Reseña eliminada"})
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except LookupError as error:
        return jsonify({"error": str(error)}), 404
