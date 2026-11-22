"""Operaciones persistentes para las conversaciones y sus mensajes."""

from datetime import datetime, timezone
from uuid import uuid4

import almacenamiento


MAX_LONGITUD_MENSAJE = 2000
FOTOS_ESPECIALISTAS_DEMO = {
    1: "/Pagina_Principal/img/carlos-gomez.png",
    4: "/Pagina_Principal/img/juan-david-almeria.png",
    6: "/Pagina_Principal/img/david-ruiz.png",
}

CONVERSACIONES_DEMO = (
    {
        "id": "juan",
        "especialista_id": 4,
        "nombre": "Juan David Almeria",
        "oficio": "Electricista",
        "ubicacion": "Popayán, Cauca",
        "foto": "/Pagina_Principal/img/juan-david-almeria.png",
        "inicio": "2026-08-21T13:29:00-05:00",
    },
    {
        "id": "carlos",
        "especialista_id": 1,
        "nombre": "Carlos Gómez",
        "oficio": "Plomero",
        "ubicacion": "Popayán, Cauca",
        "foto": "/Pagina_Principal/img/carlos-gomez.png",
        "inicio": "2026-08-21T13:29:00-05:00",
    },
)

MENSAJES_DEMO = {
    "juan": (
        ("yo", "Gracias por tu trabajo", "2026-08-21T13:29:00-05:00"),
    ),
    "carlos": (
        (
            "yo",
            "Hola Carlos, ¿cómo estás? Necesito tu servicio.",
            "2026-08-21T13:29:00-05:00",
        ),
        ("otro", "Claro que sí, cuenta conmigo.", "2026-08-21T13:31:00-05:00"),
        ("yo", "Muchas gracias por tu trabajo", "2026-08-23T18:00:00-05:00"),
    ),
}


def _inicializar_conversaciones(cuenta_id, registros):
    conversaciones = [
        registro
        for registro in registros
        if registro.get("tipo") == "conversacion"
        and registro.get("cuenta_id") == cuenta_id
    ]
    if conversaciones:
        return registros

    nuevas = []
    for contacto in CONVERSACIONES_DEMO:
        conversacion_id = f"{cuenta_id}:{contacto['id']}"
        nuevas.append({
            "tipo": "conversacion",
            "cuenta_id": cuenta_id,
            "conversacion_id": conversacion_id,
            **contacto,
        })
        for de, texto, fecha in MENSAJES_DEMO[contacto["id"]]:
            nuevas.append({
                "tipo": "mensaje",
                "id": uuid4().hex,
                "cuenta_id": cuenta_id,
                "conversacion_id": conversacion_id,
                "de": de,
                "texto": texto,
                "fecha": fecha,
            })

    registros.extend(nuevas)
    almacenamiento.guardar("mensajes", registros)
    return registros


def _conversaciones_de_cuenta(cuenta_id, registros):
    conversaciones = []
    for registro in registros:
        if (
            registro.get("tipo") != "conversacion"
            or registro.get("cuenta_id") != cuenta_id
        ):
            continue

        mensajes = [
            {
                "id": mensaje["id"],
                "tipo": "mensaje",
                "de": mensaje["de"],
                "texto": mensaje["texto"],
                "fecha": mensaje["fecha"],
            }
            for mensaje in registros
            if mensaje.get("tipo") == "mensaje"
            and mensaje.get("cuenta_id") == cuenta_id
            and mensaje.get("conversacion_id")
            == registro.get("conversacion_id")
        ]
        mensajes.sort(key=lambda mensaje: mensaje["fecha"])
        ultima_fecha = mensajes[-1]["fecha"] if mensajes else registro["inicio"]
        conversaciones.append({
            "id": registro["conversacion_id"],
            "especialista_id": registro.get("especialista_id"),
            "nombre": registro["nombre"],
            "oficio": registro["oficio"],
            "ubicacion": registro["ubicacion"],
            "foto": registro["foto"],
            "inicio": registro["inicio"],
            "tiempo": ultima_fecha,
            "mensajes": mensajes,
        })

    conversaciones.sort(
        key=lambda conversacion: conversacion["tiempo"],
        reverse=True,
    )
    return conversaciones


def consultar_mensajes(cuenta_id):
    registros = _inicializar_conversaciones(
        cuenta_id,
        almacenamiento.cargar("mensajes"),
    )
    return _conversaciones_de_cuenta(cuenta_id, registros)


def iniciar_conversacion(cuenta_id, especialista_id, nueva=False):
    if type(especialista_id) is not int or especialista_id <= 0:
        raise ValueError("Selecciona un especialista válido.")
    if not isinstance(nueva, bool):
        raise ValueError("El indicador de nueva conversación no es válido.")

    especialista = next(
        (
            elemento
            for elemento in almacenamiento.cargar("especialistas")
            if elemento.get("id") == especialista_id
        ),
        None,
    )
    if especialista is None:
        raise LookupError("No se encontró el especialista.")

    registros = almacenamiento.cargar("mensajes")
    conversacion = None
    if not nueva:
        conversacion = next(
            (
                registro
                for registro in registros
                if registro.get("tipo") == "conversacion"
                and registro.get("cuenta_id") == cuenta_id
                and (
                    registro.get("especialista_id") == especialista_id
                    or registro.get("nombre") == especialista.get("nombre")
                )
            ),
            None,
        )
    creada = conversacion is None

    if conversacion is None:
        conversacion = {
            "tipo": "conversacion",
            "cuenta_id": cuenta_id,
            "conversacion_id": (
                f"{cuenta_id}:especialista:{especialista_id}:{uuid4().hex}"
            ),
            "inicio": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        registros.append(conversacion)

    perfil = especialista.get("perfil")
    if not isinstance(perfil, dict):
        perfil = {}
    conversacion.update({
        "especialista_id": especialista_id,
        "nombre": especialista.get("nombre", ""),
        "oficio": especialista.get("profesion", ""),
        "ubicacion": especialista.get("ciudad", ""),
        "foto": (
            especialista.get("foto")
            or perfil.get("photoUrl")
            or FOTOS_ESPECIALISTAS_DEMO.get(especialista_id)
            or conversacion.get("foto", "")
        ),
    })
    almacenamiento.guardar("mensajes", registros)

    datos_conversacion = next(
        elemento
        for elemento in _conversaciones_de_cuenta(cuenta_id, registros)
        if elemento["id"] == conversacion["conversacion_id"]
    )
    return datos_conversacion, creada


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

    registros = almacenamiento.cargar("mensajes")
    conversacion = next(
        (
            registro
            for registro in registros
            if registro.get("tipo") == "conversacion"
            and registro.get("cuenta_id") == cuenta_id
            and registro.get("conversacion_id") == conversacion_id
        ),
        None,
    )
    if conversacion is None:
        raise LookupError("No se encontró la conversación.")

    mensaje = {
        "tipo": "mensaje",
        "id": uuid4().hex,
        "cuenta_id": cuenta_id,
        "conversacion_id": conversacion_id,
        "de": "yo",
        "texto": texto.strip(),
        "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    registros.append(mensaje)
    almacenamiento.guardar("mensajes", registros)
    return {
        "id": mensaje["id"],
        "tipo": "mensaje",
        "de": mensaje["de"],
        "texto": mensaje["texto"],
        "fecha": mensaje["fecha"],
    }


def eliminar_mensaje(cuenta_id, mensaje_id):
    registros = almacenamiento.cargar("mensajes")
    mensaje = next(
        (
            registro
            for registro in registros
            if registro.get("tipo") == "mensaje"
            and registro.get("cuenta_id") == cuenta_id
            and registro.get("id") == mensaje_id
        ),
        None,
    )
    if mensaje is None:
        raise LookupError("No se encontró el mensaje.")
    if mensaje.get("de") != "yo":
        raise PermissionError(
            "Solo puedes eliminar para todos los mensajes que enviaste."
        )

    registros.remove(mensaje)
    almacenamiento.guardar("mensajes", registros)
