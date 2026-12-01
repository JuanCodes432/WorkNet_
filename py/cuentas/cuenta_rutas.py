import json
import uuid
from pathlib import Path

from flask import Blueprint, jsonify, request, session
from werkzeug.exceptions import BadRequest

from especialistas import listar_especialistas
from .cuenta_gestion import (
    fn_autenticar_cuenta,
    fn_crear_cuenta,
    fn_editar_perfil,
    fn_eliminar_cuenta,
    fn_obtener_perfil,
)


cuenta_bp = Blueprint("cuentas", __name__)
MAX_REQUEST_BYTES = 64 * 1024
MAX_PROFILE_PHOTO_BYTES = 5 * 1024 * 1024
PROFILE_PHOTOS_DIR = Path(__file__).resolve().parents[2] / "data" / "profile_photos"
CITIES = [
    {"id": "popayan", "name": "Popayán, Cauca"},
    {"id": "cali", "name": "Cali, Valle del Cauca"},
    {"id": "bogota", "name": "Bogotá, D.C."},
    {"id": "medellin", "name": "Medellín, Antioquia"},
]


@cuenta_bp.after_request
def no_guardar_respuestas_de_cuenta(respuesta):
    respuesta.headers["Cache-Control"] = "no-store"
    return respuesta


def _leer_json():
    if request.mimetype != "application/json":
        raise ValueError("Envía el contenido con Content-Type application/json.")
    if (
        request.content_length is None
        or request.content_length <= 0
        or request.content_length > MAX_REQUEST_BYTES
    ):
        raise ValueError("El cuerpo debe tener entre 1 byte y 64 KB.")
    try:
        datos = request.get_json()
    except BadRequest as error:
        raise ValueError(
            "El cuerpo de la solicitud no contiene JSON válido."
        ) from error
    if not isinstance(datos, dict):
        raise ValueError("El cuerpo debe ser un objeto JSON.")
    return datos


def _leer_solicitud_cuenta():
    if request.mimetype != "multipart/form-data":
        return _leer_json(), None
    if (
        request.content_length is None
        or request.content_length <= 0
        or request.content_length > MAX_REQUEST_BYTES + MAX_PROFILE_PHOTO_BYTES
    ):
        raise ValueError("El cuerpo de la solicitud supera el tamaño permitido.")
    try:
        perfil = json.loads(request.form.get("profile", ""))
    except (TypeError, ValueError) as error:
        raise ValueError("El perfil debe contener JSON válido.") from error
    if not isinstance(perfil, dict):
        raise ValueError("El perfil debe ser un objeto JSON.")
    return {
        "email": request.form.get("email"),
        "password": request.form.get("password"),
        "profile": perfil,
    }, request.files.get("photo")


def _guardar_foto_perfil(foto):
    if foto is None or not foto.filename:
        return "", None

    contenido = foto.stream.read(MAX_PROFILE_PHOTO_BYTES + 1)
    if len(contenido) > MAX_PROFILE_PHOTO_BYTES:
        raise ValueError("La foto de perfil debe pesar 5 MB o menos.")

    if contenido.startswith(b"\xff\xd8\xff"):
        extension = "jpg"
    elif contenido.startswith(b"\x89PNG\r\n\x1a\n"):
        extension = "png"
    elif (
        len(contenido) >= 12
        and contenido[:4] == b"RIFF"
        and contenido[8:12] == b"WEBP"
    ):
        extension = "webp"
    else:
        raise ValueError("La foto debe ser una imagen JPG, PNG o WebP válida.")

    nombre = f"{uuid.uuid4().hex}.{extension}"
    PROFILE_PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    ruta = PROFILE_PHOTOS_DIR / nombre
    ruta.write_bytes(contenido)
    return f"/profile-photos/{nombre}", ruta


def _cuenta_id_actual():
    cuenta_id = session.get("cuenta_id")
    if not isinstance(cuenta_id, int):
        raise LookupError("Inicia sesión para continuar.")
    return cuenta_id


def _perfil_con_id_especialista(perfil, cuenta_id):
    if perfil.get("accountType") != "specialist":
        return perfil
    especialista = next(
        (
            elemento
            for elemento in listar_especialistas()
            if elemento.get("_cuenta_id") == cuenta_id
        ),
        None,
    )
    if especialista is None:
        return perfil
    return {**perfil, "specialistId": especialista["id"]}


def _error(error, estado):
    return jsonify({"error": str(error)}), estado


@cuenta_bp.get("/api/cities")
def consultar_ciudades():
    return jsonify(CITIES)


@cuenta_bp.post("/api/accounts")
def crear_cuenta():
    ruta_foto = None
    try:
        datos, foto = _leer_solicitud_cuenta()
        foto_url, ruta_foto = _guardar_foto_perfil(foto)
        perfil = datos.get("profile")
        if foto_url:
            perfil["photoUrl"] = foto_url
        cuenta = fn_crear_cuenta(
            datos.get("email"),
            datos.get("password"),
            perfil,
        )
    except ValueError as error:
        if ruta_foto is not None:
            ruta_foto.unlink(missing_ok=True)
        estado = 409 if str(error).startswith("Ya existe una cuenta") else 400
        return _error(error, estado)
    except OSError:
        if ruta_foto is not None:
            ruta_foto.unlink(missing_ok=True)
        return _error("No se pudo guardar la foto de perfil.", 500)

    session.clear()
    session["cuenta_id"] = cuenta.id
    session.permanent = True
    return jsonify(_perfil_con_id_especialista(cuenta.perfil, cuenta.id)), 201


@cuenta_bp.post("/api/sessions")
def iniciar_sesion():
    try:
        datos = _leer_json()
        cuenta = fn_autenticar_cuenta(datos.get("email"), datos.get("password"))
    except ValueError as error:
        return _error(error, 400)
    if cuenta is None:
        return jsonify({"error": "Correo electrónico o contraseña incorrectos."}), 401

    session.clear()
    session["cuenta_id"] = cuenta.id
    session.permanent = True
    return jsonify(_perfil_con_id_especialista(cuenta.perfil, cuenta.id))


@cuenta_bp.get("/api/me/profile")
def consultar_perfil():
    try:
        cuenta_id = _cuenta_id_actual()
        perfil = fn_obtener_perfil(cuenta_id)
        return jsonify(_perfil_con_id_especialista(perfil, cuenta_id))
    except LookupError as error:
        estado = 401 if str(error).startswith("Inicia sesión") else 404
        return _error(error, estado)


@cuenta_bp.patch("/api/me/profile")
def modificar_perfil():
    ruta_foto = None
    try:
        cuenta_id = _cuenta_id_actual()
        datos, foto = _leer_solicitud_cuenta()
        foto_url, ruta_foto = _guardar_foto_perfil(foto)
        perfil = datos.get("profile", datos)
        if foto_url:
            perfil["photoUrl"] = foto_url
        perfil = fn_editar_perfil(cuenta_id, perfil)
        return jsonify(_perfil_con_id_especialista(perfil, cuenta_id))
    except ValueError as error:
        if ruta_foto is not None:
            ruta_foto.unlink(missing_ok=True)
        return _error(error, 400)
    except LookupError as error:
        if ruta_foto is not None:
            ruta_foto.unlink(missing_ok=True)
        estado = 401 if str(error).startswith("Inicia sesión") else 404
        return _error(error, estado)
    except OSError:
        if ruta_foto is not None:
            ruta_foto.unlink(missing_ok=True)
        return _error("No se pudo guardar la foto de perfil.", 500)


@cuenta_bp.delete("/api/me/session")
def cerrar_sesion():
    if not isinstance(session.get("cuenta_id"), int):
        return jsonify({"error": "Inicia sesión para continuar."}), 401
    session.clear()
    return "", 204


@cuenta_bp.delete("/api/me/account")
def eliminar_mi_cuenta():
    try:
        fn_eliminar_cuenta(_cuenta_id_actual())
    except LookupError as error:
        estado = 401 if str(error).startswith("Inicia sesión") else 404
        return _error(error, estado)
    session.clear()
    return "", 204
