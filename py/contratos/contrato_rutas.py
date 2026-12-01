from io import BytesIO
from html import escape
import math
from datetime import datetime

from flask import Blueprint, jsonify, request, send_file, session

import almacenamiento
from cuentas.cuenta_consulta import fn_consultar_cuenta
from cuentas.cuenta_gestion import PROFILE_DEFAULTS, fn_obtener_perfil
from especialistas import (
    buscar_especialista,
    especialidad_publica,
    listar_especialistas,
)
from match_perfiles import buscar_perfiles
from mensajes import (
    consultar_acuerdo_para_contrato,
    consultar_historial_propuestas,
    confirmar_finalizacion_servicio,
    marcar_contrato_creado,
)
from .contrato_consulta import fn_consultar_contrato
from .contrato_gestion import (
    ConflictoEstadoError,
    fn_cambiar_estado_contrato,
    fn_crear_contrato,
    fn_eliminar_contrato,
    fn_modificar_contrato,
    fn_generar_informe_chat,
)
from .contrato_historial import fn_historial_contratos
from .contrato_pdf import generar_pdf_recibo


contrato_bp = Blueprint("contratos", __name__, url_prefix="/api/contratos")
mis_contratos_bp = Blueprint(
    "mis_contratos", __name__, url_prefix="/api/me/contratos"
)
demo_contratos_bp = Blueprint(
    "demo_contratos", __name__, url_prefix="/api/demo/contratos"
)
especialistas_bp = Blueprint(
    "especialistas", __name__, url_prefix="/api/especialistas"
)


def _cuenta_id_actual():
    cuenta_id = session.get("cuenta_id")
    return cuenta_id if type(cuenta_id) is int else None


def _error_sin_sesion():
    return jsonify({"error": "Inicia sesión para continuar."}), 401


def _perfiles_publicos(especialistas):
    cuenta_id = _cuenta_id_actual()
    perfiles = []
    for especialista in especialistas:
        perfil = especialidad_publica(especialista)
        perfil["es_mi_perfil"] = (
            cuenta_id is not None
            and especialista.get("_cuenta_id") == cuenta_id
        )
        perfiles.append(perfil)
    return perfiles


def _contrato_de_cuenta(contrato_id, cuenta_id):
    contrato = fn_consultar_contrato(contrato_id)
    if contrato.cliente_id != cuenta_id:
        raise PermissionError("No puedes consultar ni modificar este contrato")
    return contrato


def _rol_en_contrato(contrato, cuenta_id):
    if contrato.cliente_id == cuenta_id:
        return "cliente"
    especialista = buscar_especialista(
        contrato.especialista_id,
        incluir_archivados=True,
    )
    if especialista and especialista.get("_cuenta_id") == cuenta_id:
        return "especialista"
    raise PermissionError("No puedes consultar ni modificar este contrato")


def _contratos_de_cuenta(cuenta_id):
    resultados = []
    for contrato in fn_historial_contratos():
        try:
            rol = _rol_en_contrato(contrato, cuenta_id)
        except PermissionError:
            continue
        datos = contrato.a_diccionario()
        datos["mi_rol"] = rol
        especialista = buscar_especialista(
            contrato.especialista_id,
            incluir_archivados=True,
        )
        datos["especialista_foto"] = (
            especialista.get("foto", "") if especialista else ""
        )
        try:
            cuenta_cliente = fn_consultar_cuenta(contrato.cliente_id)
        except LookupError:
            datos["cliente_foto"] = ""
        else:
            datos["cliente_foto"] = cuenta_cliente.perfil.get("photoUrl", "")
        resultados.append(datos)
    return resultados


def _crear_contrato_de_sesion(datos):
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return None, _error_sin_sesion()
    perfil = fn_obtener_perfil(cuenta_id)
    especialista_id = datos.get("especialista_id")

    def es_especialista_seleccionado(elemento):
        if especialista_id is not None:
            return elemento.get("id") == especialista_id
        return elemento.get("nombre") == datos.get("especialista")

    especialista = next(
        (
            elemento
            for elemento in listar_especialistas()
            if es_especialista_seleccionado(elemento)
        ),
        None,
    )
    if especialista is None:
        raise ValueError("Selecciona un especialista disponible")
    conversacion_id = datos.get("conversacion_id")
    if not isinstance(conversacion_id, str) or not conversacion_id:
        raise ValueError("Inicia un chat y acuerda el precio antes de contratar.")
    conversacion = consultar_acuerdo_para_contrato(cuenta_id, conversacion_id)
    if (
        conversacion.get("especialista_id") != especialista.get("id")
        or datos.get("precio") != conversacion.get("precio_acordado")
    ):
        raise ValueError("El contrato debe respetar el precio acordado en el chat.")
    contrato = fn_crear_contrato(
        perfil["name"],
        especialista.get("nombre"),
        especialista.get("profesion"),
        datos.get("precio"),
        "",
        p_cliente_id=cuenta_id,
        p_fecha_acordada=datos.get("fecha_acordada"),
        p_estado="pendiente",
        p_especialista_id=especialista.get("id"),
    )
    marcar_contrato_creado(conversacion_id, contrato.id)
    return contrato, None


def _respuesta_contrato_solo_desde_chat():
    return jsonify({
        "error": (
            "Los servicios se crean al aceptar una propuesta "
            "registrada en una conversación."
        )
    }), 409


def _html_informe_servicio(informe):
    negociacion = "".join(
        (
            "<li><strong>Ronda "
            + escape(str(propuesta.get("ronda", "")))
            + " — "
            + escape(str(propuesta.get("tipo", "")))
            + " ("
            + escape(str(propuesta.get("estado", "")))
            + ")</strong><br>"
            + "Autor: "
            + escape(str(propuesta.get("autor_rol", "")))
            + " · Servicio: "
            + escape(str(propuesta.get("servicio", "")))
            + " · Precio: $"
            + escape(str(propuesta.get("precio", "")))
            + "<br>"
            + "Alcance: "
            + escape(str(propuesta.get("alcance", "")))
            + " · Fecha: "
            + escape(str(propuesta.get("fecha") or "No especificada"))
            + "<br>Lugar: "
            + escape(str(propuesta.get("lugar", "")))
            + " · Condiciones: "
            + escape(str(propuesta.get("condiciones", "")))
            + "<br>"
            + escape(str(propuesta.get("mensaje", "")))
            + "</li>"
        )
        for propuesta in informe.get("negociacion", [])
    )
    campos = (
        ("Cliente", informe.get("cliente")),
        ("Especialista", informe.get("especialista")),
        ("Servicio", informe.get("servicio")),
        ("Alcance", informe.get("alcance")),
        ("Fecha acordada", informe.get("fecha")),
        ("Lugar", informe.get("lugar")),
        ("Precio acordado", f"${informe.get('precio', '')} COP"),
        ("Aceptado", informe.get("fecha_aceptacion")),
        ("Finalizado", informe.get("fecha_finalizacion")),
    )
    detalles = "".join(
        "<dt>"
        + escape(etiqueta)
        + "</dt><dd>"
        + escape(str(valor or "No especificado"))
        + "</dd>"
        for etiqueta, valor in campos
    )
    return (
        "<!doctype html><html lang=\"es\"><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        "<title>Informe del servicio</title><style>"
        "body{font-family:Arial,sans-serif;max-width:760px;margin:40px auto;"
        "padding:24px;color:#172033;line-height:1.55}"
        "h1{color:#2463eb}dl{display:grid;grid-template-columns:180px 1fr;gap:8px}"
        "dt{font-weight:bold}dd{margin:0}li{margin:12px 0}"
        ".nota{margin-top:28px;padding:14px;border:1px solid #ccd5e2}"
        "@media print{body{margin:0;max-width:none}}"
        "</style><body><h1>Informe del servicio</h1><p>Identificador: "
        + escape(str(informe.get("servicio_id", "")))
        + "</p><dl>"
        + detalles
        + "</dl><h2>Resumen de la negociación</h2><ol>"
        + negociacion
        + "</ol><p class=\"nota\">"
        + escape(str(informe.get("nota", "")))
        + "</p></body></html>"
    )


def _cambiar_estado_demo(contrato_id, estado):
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return None, _error_sin_sesion()
    _contrato_de_cuenta(contrato_id, cuenta_id)
    return fn_cambiar_estado_contrato(contrato_id, estado), None


@especialistas_bp.get("")
def consultar_especialistas():
    respuesta = jsonify(_perfiles_publicos(listar_especialistas()))
    respuesta.headers["Cache-Control"] = "no-store"
    return respuesta


@especialistas_bp.get("/<int:especialista_id>/perfil")
def consultar_perfil_especialista(especialista_id):
    especialista = buscar_especialista(especialista_id)
    if especialista is None:
        return jsonify({"error": "No se encontró el perfil profesional."}), 404

    datos_perfil = especialista.get("perfil")
    if not isinstance(datos_perfil, dict):
        datos_perfil = {}
    perfil = {**PROFILE_DEFAULTS, **datos_perfil}
    nombre = especialista.get("nombre", "")
    profesion = especialista.get("profesion", "")
    ciudad = especialista.get("ciudad", "")
    descripcion = especialista.get("descripcion", "")
    perfil.update({
        "name": nombre,
        "accountType": "specialist",
        "specialistId": especialista["id"],
        "profession": profesion,
        "city": ciudad,
        "university": (
            perfil.get("university")
            or especialista.get("universidad")
            or ""
        ),
        "photoUrl": especialista.get("foto") or perfil.get("photoUrl") or "",
        "coverEyebrow": perfil.get("coverEyebrow") or profesion.upper(),
        "coverTitle": perfil.get("coverTitle") or descripcion,
        "about": perfil.get("about") or [
            descripcion,
            f"Atiende en {ciudad}. Contacta para consultar disponibilidad y "
            "coordinar el servicio.",
        ],
        "interests": perfil.get("interests") or [profesion, ciudad],
    })

    respuesta = jsonify(perfil)
    respuesta.headers["Cache-Control"] = "no-store"
    return respuesta


@especialistas_bp.get("/match")
def buscar_especialistas():
    solicitud = request.args.get("q", "").strip()
    if not solicitud or len(solicitud) > 80:
        return jsonify(
            {"error": "La búsqueda debe tener entre 1 y 80 caracteres."}
        ), 400
    respuesta = jsonify(
        _perfiles_publicos(
            buscar_perfiles(solicitud, listar_especialistas())
        )
    )
    respuesta.headers["Cache-Control"] = "no-store"
    return respuesta


def _leer_datos_json():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return None
    return datos


def _error_datos_invalidos():
    return jsonify({"error": "El cuerpo debe ser un objeto JSON válido"}), 400


def _datos_para_recibo():
    datos = _leer_datos_json()
    if datos is None:
        return None, None, _error_datos_invalidos()

    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return None, None, _error_sin_sesion()

    try:
        perfil = fn_obtener_perfil(cuenta_id)
    except LookupError as error:
        return None, None, (jsonify({"error": str(error)}), 404)

    try:
        texto = {}
        for campo in (
            "especialista",
            "servicio",
            "alcance",
            "fecha",
            "hora",
            "direccion",
            "condiciones",
        ):
            valor = datos.get(campo, "")
            if not isinstance(valor, str):
                raise ValueError(f"El campo {campo} debe ser texto")
            texto[campo] = valor.strip()

        for campo in ("especialista", "servicio"):
            if not texto[campo]:
                raise ValueError(f"El campo {campo} no puede estar vacío")

        precio = datos.get("precio")
        if (
            isinstance(precio, bool)
            or not isinstance(precio, (int, float))
            or not math.isfinite(precio)
            or precio <= 0
        ):
            raise ValueError("El precio debe ser un número mayor que cero")

        if texto["fecha"]:
            try:
                datetime.strptime(texto["fecha"], "%Y-%m-%d")
            except ValueError as error:
                raise ValueError(
                    "La fecha acordada debe tener formato AAAA-MM-DD"
                ) from error
        if texto["hora"]:
            try:
                datetime.strptime(texto["hora"], "%H:%M")
            except ValueError as error:
                raise ValueError("La hora debe tener formato HH:MM") from error

        cliente = perfil.get("name")
        if not isinstance(cliente, str) or not cliente.strip():
            raise ValueError("No se pudo consultar el nombre del cliente.")
    except ValueError as error:
        return None, None, (jsonify({"error": str(error)}), 400)

    return {
        **texto,
        "cliente": cliente.strip(),
        "precio": precio,
    }, cuenta_id, None


@contrato_bp.post("/recibo")
def crear_recibo_acuerdo():
    return _respuesta_contrato_solo_desde_chat()


@contrato_bp.post("/recibo/pdf")
def exportar_recibo_acuerdo():
    datos, _, error = _datos_para_recibo()
    if error is not None:
        return error

    pdf = generar_pdf_recibo(
        datos,
        "BORRADOR",
        servicio_completado=False,
    )
    return send_file(
        BytesIO(pdf),
        mimetype="application/pdf",
        as_attachment=True,
        download_name="recibo-acuerdo.pdf",
    )


@contrato_bp.get("")
def consultar_historial_contratos():
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _error_sin_sesion()
    contratos = fn_historial_contratos()
    return jsonify(
        [
            contrato.a_diccionario()
            for contrato in contratos
            if contrato.cliente_id == cuenta_id
        ]
    )


@contrato_bp.post("")
def crear_contrato():
    return _respuesta_contrato_solo_desde_chat()


@contrato_bp.get("/<int:contrato_id>")
def consultar_contrato(contrato_id):
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _error_sin_sesion()
    try:
        contrato = _contrato_de_cuenta(contrato_id, cuenta_id)
        return jsonify(contrato.a_diccionario())
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403
    except LookupError as error:
        return jsonify({"error": str(error)}), 404


@contrato_bp.patch("/<int:contrato_id>")
def modificar_contrato(contrato_id):
    datos = _leer_datos_json()
    if datos is None:
        return _error_datos_invalidos()

    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _error_sin_sesion()
    try:
        _contrato_de_cuenta(contrato_id, cuenta_id)
        contrato = fn_modificar_contrato(
            contrato_id,
            p_especialista=datos.get("especialista"),
            p_servicio=datos.get("servicio"),
            p_precio=datos.get("precio"),
            p_descripcion=datos.get("descripcion"),
        )
        return jsonify(contrato.a_diccionario())
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403
    except ConflictoEstadoError as error:
        return jsonify({"error": str(error)}), 409
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except LookupError as error:
        return jsonify({"error": str(error)}), 404


@contrato_bp.delete("/<int:contrato_id>")
def eliminar_contrato(contrato_id):
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _error_sin_sesion()
    try:
        _contrato_de_cuenta(contrato_id, cuenta_id)
        contrato = fn_eliminar_contrato(contrato_id)
        return jsonify(contrato.a_diccionario())
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403
    except ConflictoEstadoError as error:
        return jsonify({"error": str(error)}), 409
    except LookupError as error:
        return jsonify({"error": str(error)}), 404


@mis_contratos_bp.get("")
def consultar_mis_contratos():
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _error_sin_sesion()
    return jsonify(_contratos_de_cuenta(cuenta_id))


@mis_contratos_bp.post("")
def crear_mi_contrato():
    return _respuesta_contrato_solo_desde_chat()


@mis_contratos_bp.get("/<int:contrato_id>")
def consultar_mi_contrato(contrato_id):
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _error_sin_sesion()
    try:
        contrato = fn_consultar_contrato(contrato_id)
        rol = _rol_en_contrato(contrato, cuenta_id)
        datos = contrato.a_diccionario()
        datos["mi_rol"] = rol
        return jsonify(datos)
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403
    except LookupError as error:
        return jsonify({"error": str(error)}), 404


@mis_contratos_bp.get("/<int:contrato_id>/recibo")
def descargar_recibo_servicio_completado(contrato_id):
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _error_sin_sesion()
    try:
        contrato = fn_consultar_contrato(contrato_id)
        rol = _rol_en_contrato(contrato, cuenta_id)
        es_chat = getattr(contrato, "origen", "anterior") == "chat"
        if rol != "cliente" and not (es_chat and rol == "especialista"):
            return jsonify(
                {"error": "Solo el cliente puede descargar este recibo."}
            ), 403
        if contrato.estado != "completado":
            return jsonify(
                {
                    "error": (
                        "El recibo estará disponible cuando el servicio "
                        "esté completado."
                    )
                }
            ), 409

        if es_chat:
            informe = contrato.informe
            if not isinstance(informe, dict):
                informe = fn_generar_informe_chat(
                    contrato,
                    consultar_historial_propuestas(
                        contrato.conversacion_id
                    ),
                )
            fecha = contrato.fecha_acordada
            datos = {
                "cliente": contrato.cliente,
                "especialista": contrato.especialista,
                "servicio": contrato.servicio,
                "alcance": contrato.descripcion,
                "fecha": fecha,
                "lugar": contrato.lugar,
                "condiciones": contrato.condiciones,
                "precio": contrato.precio,
                "fecha_aceptacion": (
                    informe.get("fecha_aceptacion")
                    or contrato.fecha_aceptacion
                ),
                "fecha_confirmacion_cliente": (
                    informe.get("fecha_confirmacion_cliente")
                    or contrato.confirmacion_cliente_fecha
                ),
                "fecha_confirmacion_especialista": (
                    informe.get("fecha_confirmacion_especialista")
                    or contrato.confirmacion_especialista_fecha
                ),
                "fecha_finalizacion": (
                    informe.get("fecha_finalizacion")
                    or contrato.fecha_finalizacion
                ),
                "negociacion": informe.get("negociacion", []),
            }
        else:
            fecha_completado = (
                contrato.fecha_actualizacion or contrato.fecha_creacion
            )
            fecha, _, hora = fecha_completado.partition(" ")
            datos = {
                "cliente": contrato.cliente,
                "especialista": contrato.especialista,
                "servicio": contrato.servicio,
                "alcance": contrato.descripcion,
                "fecha": fecha,
                "hora": hora,
                "direccion": "No registrada",
                "precio": contrato.precio,
                "condiciones": "Servicio registrado como completado en WorkNet.",
            }
        pdf = generar_pdf_recibo(
            datos,
            contrato.id,
        )
        return send_file(
            BytesIO(pdf),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"recibo-worknet-{contrato.id}.pdf",
        )
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403
    except LookupError as error:
        return jsonify({"error": str(error)}), 404
    except ConflictoEstadoError as error:
        return jsonify({"error": str(error)}), 409
    except ValueError as error:
        return jsonify({"error": str(error)}), 400


@mis_contratos_bp.get("/<int:contrato_id>/informe")
def descargar_informe_servicio(contrato_id):
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _error_sin_sesion()
    try:
        contrato = fn_consultar_contrato(contrato_id)
        _rol_en_contrato(contrato, cuenta_id)
        if getattr(contrato, "origen", "anterior") != "chat":
            return jsonify(
                {"error": "Este servicio no tiene un informe de negociación."}
            ), 404
        if contrato.estado != "completado" or not isinstance(
            contrato.informe,
            dict,
        ):
            return jsonify(
                {"error": "El informe estará disponible al completar el servicio."}
            ), 409
        contenido = _html_informe_servicio(contrato.informe)
        return send_file(
            BytesIO(contenido.encode("utf-8")),
            mimetype="text/html; charset=utf-8",
            as_attachment=True,
            download_name=f"informe-servicio-{contrato.id}.html",
        )
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403
    except LookupError as error:
        return jsonify({"error": str(error)}), 404


@mis_contratos_bp.post(
    "/<int:contrato_id>/confirmar-finalizacion"
)
def confirmar_finalizacion_servicio_chat(contrato_id):
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _error_sin_sesion()
    try:
        contrato = fn_consultar_contrato(contrato_id)
        _rol_en_contrato(contrato, cuenta_id)
        if getattr(contrato, "origen", "anterior") != "chat":
            raise ConflictoEstadoError(
                "La confirmación solo corresponde a servicios del chat."
            )
        resultado = confirmar_finalizacion_servicio(cuenta_id, contrato_id)
        return jsonify(resultado)
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403
    except ConflictoEstadoError as error:
        return jsonify({"error": str(error)}), 409
    except LookupError as error:
        return jsonify({"error": str(error)}), 404
    except ValueError as error:
        return jsonify({"error": str(error)}), 400


@mis_contratos_bp.patch("/<int:contrato_id>")
def actualizar_mi_contrato(contrato_id):
    datos = _leer_datos_json()
    if datos is None:
        return _error_datos_invalidos()
    cuenta_id = _cuenta_id_actual()
    if cuenta_id is None:
        return _error_sin_sesion()
    try:
        contrato = fn_consultar_contrato(contrato_id)
        rol = _rol_en_contrato(contrato, cuenta_id)
        estado = datos.get("estado")
        descripcion = datos.get("descripcion")
        es_chat = getattr(contrato, "origen", "anterior") == "chat"

        if es_chat:
            if estado != "completado" or descripcion is not None:
                raise ConflictoEstadoError(
                    "Confirma la finalización con la nueva operación del servicio."
                )
            raise ConflictoEstadoError(
                "Usa la confirmación de finalización para completar el servicio."
            )

        if rol == "cliente":
            if estado != "cancelado" or descripcion is not None:
                raise PermissionError(
                    "El cliente solo puede cancelar el servicio."
                )
            contrato = fn_cambiar_estado_contrato(contrato_id, estado)
        else:
            estados_especialista = {
                "pendiente": {"activo", "rechazado"},
                "activo": {"completado"},
            }
            permitidos = estados_especialista.get(contrato.estado, set())
            if estado is not None and estado not in permitidos:
                if not permitidos:
                    raise ValueError("Este servicio ya no admite cambios.")
                raise ValueError(
                    f"El especialista no puede cambiar el estado "
                    f"'{contrato.estado}' a '{estado}'."
                )
            if descripcion is not None:
                if (
                    not isinstance(descripcion, str)
                    or not descripcion.strip()
                    or len(descripcion) > 4000
                ):
                    raise ValueError(
                        "La descripción debe tener entre 1 y 4000 caracteres."
                    )
                if contrato.estado not in ("pendiente", "activo"):
                    raise ValueError(
                        "No se puede editar la descripción de un servicio cerrado."
                    )
                contrato = fn_modificar_contrato(
                    contrato_id,
                    p_descripcion=descripcion.strip(),
                )
            if estado is not None:
                if estado in ("activo", "completado") and not str(
                    contrato.descripcion or ""
                ).strip():
                    raise ValueError(
                        "El especialista debe completar la descripción del servicio."
                    )
                contrato = fn_cambiar_estado_contrato(contrato_id, estado)
            if descripcion is None and estado is None:
                raise ValueError("Indica una descripción o un estado válido.")

        resultado = contrato.a_diccionario()
        resultado["mi_rol"] = rol
        return jsonify(resultado)
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403
    except ConflictoEstadoError as error:
        return jsonify({"error": str(error)}), 409
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except LookupError as error:
        return jsonify({"error": str(error)}), 404


@demo_contratos_bp.post("/<int:contrato_id>/aceptar")
def aceptar_contrato_en_demo(contrato_id):
    try:
        contrato, error_sesion = _cambiar_estado_demo(contrato_id, "activo")
        if error_sesion is not None:
            return error_sesion
        return jsonify(contrato.a_diccionario())
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403
    except ConflictoEstadoError as error:
        return jsonify({"error": str(error)}), 409
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except LookupError as error:
        return jsonify({"error": str(error)}), 404


@demo_contratos_bp.post("/<int:contrato_id>/rechazar")
def rechazar_contrato_en_demo(contrato_id):
    try:
        contrato, error_sesion = _cambiar_estado_demo(contrato_id, "rechazado")
        if error_sesion is not None:
            return error_sesion
        return jsonify(contrato.a_diccionario())
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403
    except ConflictoEstadoError as error:
        return jsonify({"error": str(error)}), 409
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except LookupError as error:
        return jsonify({"error": str(error)}), 404
