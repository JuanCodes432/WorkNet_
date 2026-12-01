"""Crea o reinicia las cuentas y reseñas de demostración de WorkNet."""

import argparse
from io import BytesIO
import math
import secrets
import struct
from types import SimpleNamespace
import zlib

import almacenamiento
from cuentas.cuenta_rutas import PROFILE_PHOTOS_DIR, _guardar_foto_perfil
from cuentas.cuenta_consulta import fn_consultar_cuenta_por_email
from cuentas.cuenta_gestion import (
    fn_crear_cuenta,
    fn_editar_perfil,
)
from contratos.contrato_consulta import fn_consultar_contrato
from contratos.contrato_modelo import Contrato
from contratos.contrato_gestion import (
    fn_eliminar_servicio_demo_chat,
)
from especialistas import listar_especialistas
from mensajes import (
    aceptar_propuesta,
    confirmar_finalizacion_servicio,
    consultar_conversaciones_demo,
    eliminar_conversaciones_demo,
    enviar_mensaje,
    enviar_propuesta,
    iniciar_conversacion_demo,
)
from resenas import (
    fn_crear_resena,
    fn_eliminar_resena,
    fn_modificar_resena,
)


PROFESIONAL = {
    "email": "especialista.electricidad@demo.worknet.local",
    "profile": {
        "accountType": "specialist",
        "name": "Alba Demo Uno",
        "profession": "Electricista residencial",
        "city": "Popayán, Cauca",
        "tarifa": 150000,
        "university": "SENA, Regional Cauca",
        "photoUrl": "",
        "coverEyebrow": "Electricidad residencial en Popayán",
        "coverTitle": "Soluciones eléctricas residenciales, explicadas con claridad",
        "about": [
            "Soy técnico electricista y atiendo hogares de Popayán con un trato claro y cuidadoso. "
            "Realizo instalación de luminarias, cambio de tomacorrientes e interruptores, "
            "revisión de tableros y diagnóstico de fallas de iluminación. "
            "Antes de empezar explico el alcance y el costo; al finalizar verifico el "
            "funcionamiento y dejo el espacio ordenado. "
            "Atiendo de lunes a viernes y los sábados con cita previa; escríbeme para "
            "contarme qué necesitas y coordinar una visita."
        ],
        "interests": [
            "Instalación de luminarias",
            "Revisión de tableros",
            "Tomacorrientes e interruptores",
            "Mantenimiento preventivo",
        ],
        "education": [
            {
                "program": "Técnico en instalaciones eléctricas residenciales (2019)",
                "institution": "SENA, Regional Cauca",
                "place": "Popayán, Cauca",
            }
        ],
        "experience": [
            {
                "role": "Electricista residencial independiente",
                "company": "Servicios eléctricos independientes",
                "period": "2021–actualidad",
                "description": (
                    "Diagnóstico y mantenimiento de instalaciones domésticas, "
                    "con explicación previa del alcance y verificación al terminar."
                ),
            }
        ],
        "activity": [
            {
                "title": "Revisión preventiva de tablero residencial",
                "date": "2026",
                "description": "Actividad de demostración; revisión y ajuste de conexiones.",
            },
            {
                "title": "Instalación de luminarias LED",
                "date": "2026",
                "description": "Actividad de demostración; montaje y prueba de interruptores.",
            },
        ],
        "punctuality": {"onTime": 7, "total": 8},
        "hasUnreadMessages": False,
        "shareUrl": "",
    },
}

CLIENTE = {
    "email": "cliente.principal@demo.worknet.local",
    "profile": {
        "accountType": "client",
        "name": "Mariela Cerón Pino",
        "profession": "Docente de primaria",
        "city": "Popayán, Cauca",
        "university": "Universidad del Cauca",
        "photoUrl": "/profile-photos/afc199f54e2d4c7499ea6f10d3983af0.png",
        "coverEyebrow": "Cliente de WorkNet",
        "coverTitle": "Contrataciones claras y cuidadas en Popayán",
        "about": [
            "Soy docente y vivo en Popayán; prefiero coordinar con claridad los arreglos del hogar. "
            "Valoro que expliquen el alcance y el costo antes de comenzar. "
            "Procuro dejar el espacio preparado y acordar la visita con tiempo."
        ],
        "interests": [
            "Mantenimiento del hogar",
            "Instalaciones seguras",
            "Cuidado de espacios interiores",
        ],
        "education": [
            {
                "program": "Licenciatura en Educación Básica",
                "institution": "Universidad del Cauca",
                "place": "Popayán, Cauca",
            }
        ],
        "experience": [
            {
                "role": "Docente de primaria",
                "company": "Educación básica",
                "period": "2021–actualidad",
                "description": "Planeación de actividades y acompañamiento escolar.",
            }
        ],
        "activity": [],
        "punctuality": {"onTime": 0, "total": 0},
        "hasUnreadMessages": False,
        "shareUrl": "",
    },
}

PROFESIONAL_INTERACTIVO = {
    "email": "especialista.instalaciones@demo.worknet.local",
    "profile": {
        "accountType": "specialist",
        "name": "Bruno Demo Dos",
        "profession": "Electricista residencial",
        "city": "Popayán, Cauca",
        "tarifa": 135000,
        "university": "SENA, Regional Cauca",
        "photoUrl": "",
        "coverEyebrow": "Electricidad residencial en Popayán",
        "coverTitle": "Acuerdos claros para instalaciones seguras",
        "about": [
            "Soy electricista residencial y atiendo hogares de Popayán con "
            "explicaciones claras antes de iniciar. Reviso luminarias, "
            "tomacorrientes e interruptores, y coordino cada visita con "
            "alcance y precio acordados."
        ],
        "interests": [
            "Instalación de luminarias",
            "Revisión de tomacorrientes",
            "Mantenimiento preventivo",
        ],
        "education": [
            {
                "program": "Técnico en instalaciones eléctricas residenciales",
                "institution": "SENA, Regional Cauca",
                "place": "Popayán, Cauca",
            }
        ],
        "experience": [
            {
                "role": "Electricista residencial independiente",
                "company": "Servicios eléctricos independientes",
                "period": "2022–actualidad",
                "description": (
                    "Instalación y revisión de puntos eléctricos en viviendas, "
                    "con verificación del funcionamiento al finalizar."
                ),
            }
        ],
        "activity": [],
        "punctuality": {"onTime": 0, "total": 0},
        "hasUnreadMessages": False,
        "shareUrl": "",
    },
}

CLIENTE_INTERACTIVO = {
    "email": "cliente.interactivo@demo.worknet.local",
    "profile": {
        "accountType": "client",
        "name": "Celia Monteverde Demo",
        "profession": "Diseñadora independiente",
        "city": "Popayán, Cauca",
        "university": "Universidad del Cauca",
        "photoUrl": "/profile-photos/demo-interactivo-cliente.png",
        "coverEyebrow": "Cliente de demostración",
        "coverTitle": "Coordinación clara para mejorar el hogar",
        "about": [
            "Trabajo como diseñadora independiente en Popayán y valoro "
            "conversar el alcance antes de acordar un servicio. Me gusta "
            "coordinar horarios con tiempo y dejar claros los detalles de "
            "cada visita."
        ],
        "interests": [
            "Mantenimiento del hogar",
            "Iluminación interior",
            "Instalaciones seguras",
        ],
        "education": [
            {
                "program": "Diseño de interiores",
                "institution": "Universidad del Cauca",
                "place": "Popayán, Cauca",
            }
        ],
        "experience": [
            {
                "role": "Diseñadora independiente",
                "company": "Proyectos residenciales",
                "period": "2022–actualidad",
                "description": (
                    "Acompañamiento en propuestas de distribución e "
                    "iluminación para espacios residenciales."
                ),
            }
        ],
        "activity": [],
        "punctuality": {"onTime": 0, "total": 0},
        "hasUnreadMessages": False,
        "shareUrl": "",
    },
}

PROFESIONAL_SECUNDARIO = {
    "email": "especialista.plomeria@demo.worknet.local",
    "profile": {
        "accountType": "specialist",
        "name": "Ciro Demo Tres",
        "profession": "Plomero residencial",
        "city": "Popayán, Cauca",
        "tarifa": 120000,
        "university": "SENA, Regional Cauca",
        "photoUrl": "",
        "coverEyebrow": "Plomería residencial en Popayán",
        "coverTitle": "Reparaciones de agua con alcance y precio claros",
        "about": [
            "Atiendo reparaciones e instalaciones de plomería en viviendas. "
            "Explico el diagnóstico, el alcance y la tarifa antes de comenzar."
        ],
        "interests": ["Reparación de fugas", "Grifería", "Mantenimiento"],
        "education": [{
            "program": "Técnico en instalaciones hidráulicas",
            "institution": "SENA, Regional Cauca",
            "place": "Popayán, Cauca",
        }],
        "experience": [{
            "role": "Plomero residencial",
            "company": "Servicios de plomería",
            "period": "2022-actualidad",
            "description": "Reparación e instalación en espacios residenciales.",
        }],
        "activity": [],
        "punctuality": {"onTime": 0, "total": 0},
        "hasUnreadMessages": False,
        "shareUrl": "",
    },
}

CLIENTE_SECUNDARIO = {
    "email": "cliente.secundario@demo.worknet.local",
    "profile": {
        "accountType": "client",
        "name": "Sofía Demo",
        "profession": "Cliente",
        "city": "Popayán, Cauca",
        "photoUrl": "",
        "about": ["Cuenta de demostración para interacción desde el chat."],
    },
}

CONVERSACIONES_INTERACTIVAS_DEMO = (
    {
        "demo_id": "worknet-cargar-demo-chat-interactivo-dos",
        "mensaje": (
            "Hola, quisiera revisar una luminaria y un tomacorriente. "
            "¿Podemos acordar el alcance y el precio por este chat?"
        ),
    },
    {
        "demo_id": "worknet-cargar-demo-chat-interactivo-tres",
        "mensaje": (
            "Hola, quisiera consultar una reparación de plomería y coordinar "
            "el alcance del servicio."
        ),
    },
)

RESENA_SERVICIO_COMPLETADO_DEMO = {
    "calificacion": 5,
    "comentario": (
        "Servicio de demostración completado; el alcance y la tarifa se "
        "confirmaron por el chat."
    ),
}

CUENTAS_DEMO = (
    ("profesional", PROFESIONAL, "especialista"),
    ("cliente", CLIENTE, "cliente"),
    (
        "profesional_interactivo",
        PROFESIONAL_INTERACTIVO,
        "especialista interactivo",
    ),
    ("cliente_interactivo", CLIENTE_INTERACTIVO, "cliente interactivo"),
    ("profesional_secundario", PROFESIONAL_SECUNDARIO, "especialista secundario"),
    ("cliente_secundario", CLIENTE_SECUNDARIO, "cliente secundario"),
)

AVATAR_SIZE = 512
AVATAR_FONDO = "#e3f4fc"
AVATAR_AZUL = "#2463eb"

SERVICIOS_CHAT_DEMO = (
    {
        "demo_id": "worknet-cargar-demo-pendiente-sin-confirmar",
        "servicio": "Instalación de iluminación LED",
        "alcance": "Instalar una luminaria y verificar el interruptor.",
        "precio": 150000,
        "fecha": "2026-12-15",
        "lugar": "Popayán, Cauca",
        "condiciones": "El cliente aporta la luminaria.",
        "mensaje": (
            "Quisiera coordinar la instalación y confirmar el funcionamiento "
            "del interruptor."
        ),
        "estado": "pendiente",
        "confirmaciones": 0,
    },
    {
        "demo_id": "worknet-cargar-demo-pendiente-confirmado",
        "servicio": "Cambio de tomacorriente",
        "alcance": "Cambiar un tomacorriente y probar su funcionamiento.",
        "precio": 95000,
        "fecha": "2026-12-18",
        "lugar": "Popayán, Cauca",
        "condiciones": "El cliente aporta el repuesto.",
        "mensaje": "Quisiera cambiar un tomacorriente y verificar la conexión.",
        "estado": "pendiente",
        "confirmaciones": 1,
    },
    {
        "demo_id": "worknet-cargar-demo-completado",
        "servicio": "Revisión preventiva del tablero residencial",
        "alcance": (
            "Revisar conexiones visibles y comprobar el circuito de iluminación."
        ),
        "precio": 180000,
        "fecha": "2026-11-30",
        "lugar": "Popayán, Cauca",
        "condiciones": "La revisión no incluye cambio de piezas.",
        "mensaje": (
            "Necesito una revisión preventiva del tablero y una prueba del "
            "circuito de iluminación."
        ),
        "estado": "completado",
        "confirmaciones": 2,
    },
)

IDS_CONVERSACIONES_DEMO = tuple(
    servicio["demo_id"] for servicio in SERVICIOS_CHAT_DEMO
) + tuple(
    conversacion["demo_id"]
    for conversacion in CONVERSACIONES_INTERACTIVAS_DEMO
)


def _rgb(color):
    return bytes.fromhex(color.lstrip("#"))


def _pintar_elipse(pixeles, centro_x, centro_y, radio_x, radio_y, color):
    tono = _rgb(color)
    limite_y = range(max(0, centro_y - radio_y), min(AVATAR_SIZE, centro_y + radio_y))
    for y in limite_y:
        proporcion_y = (y - centro_y) / radio_y
        alcance_x = int(radio_x * math.sqrt(1 - proporcion_y * proporcion_y))
        inicio_x = max(0, centro_x - alcance_x)
        fin_x = min(AVATAR_SIZE, centro_x + alcance_x)
        for x in range(inicio_x, fin_x):
            inicio = (y * AVATAR_SIZE + x) * 3
            pixeles[inicio:inicio + 3] = tono


def _pintar_poligono(pixeles, puntos, color):
    tono = _rgb(color)
    inicio_y = max(0, min(punto[1] for punto in puntos))
    fin_y = min(AVATAR_SIZE, max(punto[1] for punto in puntos))
    for y in range(inicio_y, fin_y):
        cruces = []
        for indice, (x1, y1) in enumerate(puntos):
            x2, y2 = puntos[(indice + 1) % len(puntos)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                cruces.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        cruces.sort()
        for indice in range(0, len(cruces) - 1, 2):
            inicio_x = max(0, int(cruces[indice]))
            fin_x = min(AVATAR_SIZE, int(cruces[indice + 1]))
            for x in range(inicio_x, fin_x):
                inicio = (y * AVATAR_SIZE + x) * 3
                pixeles[inicio:inicio + 3] = tono


def _png_chunk(tipo, contenido):
    datos = tipo + contenido
    return (
        struct.pack(">I", len(contenido))
        + datos
        + struct.pack(">I", zlib.crc32(datos) & 0xFFFFFFFF)
    )


def _crear_avatar_png(tipo):
    fondo = _rgb(AVATAR_FONDO)
    pixeles = bytearray(fondo * (AVATAR_SIZE * AVATAR_SIZE))
    _pintar_elipse(pixeles, 256, 256, 222, 222, "#d5edf9")

    color_cabello = "#293750" if tipo == "professional" else "#3b3048"
    color_piel = "#efc49e" if tipo == "professional" else "#d99c78"
    color_camisa = AVATAR_AZUL if tipo == "professional" else "#427cae"
    _pintar_poligono(
        pixeles,
        [(52, 512), (87, 427), (162, 382), (350, 382), (425, 427), (460, 512)],
        color_camisa,
    )
    _pintar_poligono(
        pixeles,
        [(205, 378), (256, 432), (307, 378), (284, 365), (228, 365)],
        "#ffffff",
    )
    _pintar_poligono(
        pixeles,
        [(226, 318), (286, 318), (286, 392), (256, 412), (226, 392)],
        color_piel,
    )
    _pintar_elipse(pixeles, 256, 221, 123, 151, color_cabello)
    _pintar_elipse(pixeles, 160, 228, 22, 34, color_piel)
    _pintar_elipse(pixeles, 352, 228, 22, 34, color_piel)
    _pintar_elipse(pixeles, 256, 218, 96, 119, color_piel)
    _pintar_elipse(pixeles, 256, 139, 107, 69, color_cabello)
    if tipo == "client":
        _pintar_elipse(pixeles, 347, 142, 30, 30, "#3b3048")

    _pintar_poligono(pixeles, [(214, 208), (239, 204), (239, 210), (214, 215)], color_cabello)
    _pintar_poligono(pixeles, [(273, 204), (298, 208), (298, 215), (273, 210)], color_cabello)
    _pintar_elipse(pixeles, 227, 226, 5, 7, "#253348")
    _pintar_elipse(pixeles, 285, 226, 5, 7, "#253348")
    _pintar_poligono(pixeles, [(253, 232), (246, 260), (260, 260)], "#c88b6d")
    _pintar_poligono(pixeles, [(236, 281), (276, 281), (269, 289), (243, 289)], "#9f4f50")

    filas = []
    ancho_fila = AVATAR_SIZE * 3
    for y in range(AVATAR_SIZE):
        inicio = y * ancho_fila
        filas.append(b"\x00" + pixeles[inicio:inicio + ancho_fila])
    cabecera = struct.pack(">IIBBBBB", AVATAR_SIZE, AVATAR_SIZE, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", cabecera)
        + _png_chunk(b"IDAT", zlib.compress(b"".join(filas)))
        + _png_chunk(b"IEND", b"")
    )


def _foto_perfil_existe(url):
    prefijo = "/profile-photos/"
    if not isinstance(url, str) or not url.startswith(prefijo):
        return False
    nombre = url[len(prefijo):]
    if not nombre or "/" in nombre or "\\" in nombre:
        return False
    return (PROFILE_PHOTOS_DIR / nombre).is_file()


def _asegurar_foto_demo(datos, cuenta=None):
    perfil = datos["profile"]
    foto_actual = (cuenta.perfil or {}).get("photoUrl", "") if cuenta else ""
    if _foto_perfil_existe(foto_actual):
        perfil["photoUrl"] = foto_actual
    if not _foto_perfil_existe(perfil.get("photoUrl", "")):
        tipo = "professional" if perfil["accountType"] == "specialist" else "client"
        archivo = SimpleNamespace(
            filename="avatar-demo.png",
            stream=BytesIO(_crear_avatar_png(tipo)),
        )
        foto_url, _ = _guardar_foto_perfil(archivo)
        perfil["photoUrl"] = foto_url
    tipo = "especialista" if perfil["accountType"] == "specialist" else "cliente"
    print(f"Foto demo de {tipo}: asignada.")


def _nueva_contrasena_demo():
    return secrets.token_urlsafe(24)


def _validar_cuenta_demo(cuenta, perfil_esperado):
    if not cuenta or not cuenta.email.lower().endswith("@demo.worknet.local"):
        if cuenta is not None:
            raise ValueError(
                "El correo configurado para la demostración no es de su dominio."
            )
        return
    perfil_actual = cuenta.perfil
    if perfil_actual.get("accountType") != perfil_esperado["accountType"]:
        raise ValueError(
            "El correo demo ya pertenece a una cuenta con otro perfil; "
            "no se modificó."
        )


def _validar_propiedad_conversaciones_demo(cuentas_demo):
    cuentas_propias = {
        cuenta.id for cuenta in cuentas_demo.values() if cuenta is not None
    }
    conversaciones_registradas = [
        registro
        for registro in almacenamiento.cargar("mensajes")
        if registro.get("tipo") == "conversacion"
        and registro.get("demo_id") in IDS_CONVERSACIONES_DEMO
    ]
    for conversacion in conversaciones_registradas:
        participantes = set(conversacion.get("participantes", []))
        if not participantes or not participantes.issubset(cuentas_propias):
            raise ValueError(
                "Una conversación demo está asociada a cuentas ajenas; "
                "no se modificó."
            )


def _reiniciar_datos_demo(cuentas_demo):
    _validar_propiedad_conversaciones_demo(cuentas_demo)
    conversaciones_demo = consultar_conversaciones_demo(
        IDS_CONVERSACIONES_DEMO
    )
    ids_conversacion = {conversacion["id"] for conversacion in conversaciones_demo}
    servicios_chat_demo = [
        contrato
        for contrato in _historial_contratos_sin_migrar()
        if contrato.origen == "chat"
        and contrato.estado != "eliminado"
        and contrato.conversacion_id in ids_conversacion
    ]
    ids_contrato = {contrato.id for contrato in servicios_chat_demo}
    resenas = [
        resena
        for resena in almacenamiento.cargar("resenas")
        if resena.get("contrato_id") in ids_contrato
    ]
    resenas_eliminadas = 0
    for resena in resenas:
        fn_eliminar_resena(resena["id"], resena["cliente"])
        resenas_eliminadas += 1
    if resenas_eliminadas:
        print(f"Reseñas demo retiradas: {resenas_eliminadas}.")

    for contrato in servicios_chat_demo:
        fn_eliminar_servicio_demo_chat(
            contrato.id,
            contrato.conversacion_id,
        )
    if servicios_chat_demo:
        print(
            f"Servicios demo retirados: {len(servicios_chat_demo)}."
        )

    conversaciones_eliminadas = eliminar_conversaciones_demo(
        IDS_CONVERSACIONES_DEMO
    )
    if conversaciones_eliminadas:
        print(
            "Conversaciones y propuestas demo eliminadas: "
            f"{conversaciones_eliminadas}."
        )

def _guardar_cuenta_demo(datos, contrasena):
    cuenta = fn_consultar_cuenta_por_email(datos["email"])
    perfil = datos["profile"]
    _validar_cuenta_demo(cuenta, perfil)
    _asegurar_foto_demo(datos, cuenta)
    tipo = "especialista" if perfil["accountType"] == "specialist" else "cliente"
    if cuenta is None:
        cuenta = fn_crear_cuenta(datos["email"], contrasena, perfil)
        print(f"Cuenta demo de {tipo}: creada.")
    else:
        fn_editar_perfil(cuenta.id, perfil)
        print(f"Cuenta demo de {tipo}: perfil actualizado.")
    return cuenta


def _historial_contratos_sin_migrar():
    return [
        Contrato.desde_diccionario(datos)
        for datos in almacenamiento.cargar("contratos")
    ]


def _id_especialista_demo(cuenta_profesional):
    especialista = next(
        (
            elemento
            for elemento in listar_especialistas()
            if elemento.get("_cuenta_id") == cuenta_profesional.id
        ),
        None,
    )
    if especialista is None:
        raise LookupError("No se encontró el perfil profesional de demostración.")
    return especialista["id"]


def _asegurar_resena_chat_demo(contrato, cuenta_cliente):
    resenas = [
        resena
        for resena in almacenamiento.cargar("resenas")
        if resena.get("contrato_id") == contrato.id
    ]
    if len(resenas) > 1:
        raise ValueError("El servicio demo tiene reseñas duplicadas.")
    if not resenas:
        fn_crear_resena(
            contrato.id,
            cuenta_cliente.perfil["name"],
            RESENA_SERVICIO_COMPLETADO_DEMO["calificacion"],
            RESENA_SERVICIO_COMPLETADO_DEMO["comentario"],
        )
        print("Reseña demo del servicio completado: creada.")
        return

    resena = resenas[0]
    if resena["cliente"] != cuenta_cliente.perfil["name"]:
        raise ValueError("La reseña del servicio demo tiene otro autor.")
    if (
        resena["calificacion"] != RESENA_SERVICIO_COMPLETADO_DEMO["calificacion"]
        or resena["comentario"] != RESENA_SERVICIO_COMPLETADO_DEMO["comentario"]
    ):
        fn_modificar_resena(
            resena["id"],
            cuenta_cliente.perfil["name"],
            p_calificacion=RESENA_SERVICIO_COMPLETADO_DEMO["calificacion"],
            p_comentario=RESENA_SERVICIO_COMPLETADO_DEMO["comentario"],
        )
        print("Reseña demo del servicio completado: actualizada.")
    else:
        print("Reseña demo del servicio completado: ya existe; omitida.")


def _buscar_servicio_chat_demo(conversacion_id):
    servicios = [
        contrato
        for contrato in _historial_contratos_sin_migrar()
        if contrato.estado != "eliminado"
        and contrato.origen == "chat"
        and contrato.conversacion_id == conversacion_id
    ]
    if len(servicios) > 1:
        raise ValueError("La conversación demo tiene servicios duplicados.")
    return servicios[0] if servicios else None


def _asegurar_confirmacion_pendiente_demo(
    contrato,
    cuenta_profesional,
    confirmaciones_esperadas,
):
    cantidad_confirmaciones = sum((
        bool(contrato.confirmacion_cliente_fecha),
        bool(contrato.confirmacion_especialista_fecha),
    ))
    if confirmaciones_esperadas == 0 and cantidad_confirmaciones != 0:
        raise ValueError(
            "El servicio demo pendiente no debe tener confirmaciones."
        )
    if confirmaciones_esperadas == 1 and cantidad_confirmaciones == 0:
        confirmar_finalizacion_servicio(
            cuenta_profesional.id,
            contrato.id,
        )
    elif cantidad_confirmaciones != confirmaciones_esperadas:
        raise ValueError(
            "El número de confirmaciones del servicio demo no coincide."
        )
    return fn_consultar_contrato(contrato.id)


def _completar_servicio_chat_demo(
    contrato,
    cuenta_profesional,
    cuenta_cliente,
):
    for campo, cuenta in (
        ("confirmacion_especialista_fecha", cuenta_profesional),
        ("confirmacion_cliente_fecha", cuenta_cliente),
    ):
        if getattr(contrato, campo) is None:
            confirmar_finalizacion_servicio(cuenta.id, contrato.id)
            contrato = fn_consultar_contrato(contrato.id)
    if contrato.estado != "completado" or contrato.informe is None:
        raise ValueError(
            "El servicio demo completado no tiene ambas confirmaciones "
            "y su informe."
        )
    return contrato


def _asegurar_servicio_chat_demo(
    datos,
    cuenta_profesional,
    cuenta_cliente,
    especialista_id,
):
    conversacion = iniciar_conversacion_demo(
        cuenta_cliente.id,
        especialista_id,
        datos["demo_id"],
    )
    servicio = _buscar_servicio_chat_demo(conversacion["id"])
    if servicio is not None:
        coincide = (
            servicio.cliente_id == cuenta_cliente.id
            and servicio.especialista_id == especialista_id
            and servicio.servicio == datos["servicio"]
            and servicio.descripcion == datos["alcance"]
            and servicio.precio == datos["precio"]
            and servicio.fecha_acordada == datos["fecha"]
            and servicio.lugar == datos["lugar"]
            and servicio.condiciones == datos["condiciones"]
        )
        if not coincide:
            raise ValueError(
                "Los términos del servicio demo no coinciden; "
                "ejecuta --reiniciar para recrearlo."
            )
        if servicio.estado == "pendiente" and datos["estado"] == "completado":
            servicio = _completar_servicio_chat_demo(
                servicio,
                cuenta_profesional,
                cuenta_cliente,
            )
        elif servicio.estado != datos["estado"]:
            raise ValueError(
                "El estado del servicio demo no coincide; "
                "ejecuta --reiniciar para recrearlo."
            )
        elif servicio.estado == "pendiente":
            servicio = _asegurar_confirmacion_pendiente_demo(
                servicio,
                cuenta_profesional,
                datos["confirmaciones"],
            )
        elif servicio.estado == "completado":
            servicio = _completar_servicio_chat_demo(
                servicio,
                cuenta_profesional,
                cuenta_cliente,
            )
        print(f"Servicio demo {datos['estado']}: ya existe; verificado.")
        return servicio

    if conversacion.get("contrato_id") is not None:
        raise ValueError(
            "La conversación demo ya contiene un servicio; "
            "ejecuta --reiniciar para recrearla."
        )
    if not any(
        mensaje.get("de") == "yo" and mensaje.get("tipo") == "mensaje"
        for mensaje in conversacion["mensajes"]
    ):
        enviar_mensaje(
            cuenta_cliente.id,
            conversacion["id"],
            datos["mensaje"],
        )
        conversacion = iniciar_conversacion_demo(
            cuenta_cliente.id,
            especialista_id,
            datos["demo_id"],
        )

    terminos = {
        campo: datos[campo]
        for campo in (
            "servicio",
            "alcance",
            "precio",
            "fecha",
            "lugar",
            "condiciones",
        )
    }
    propuesta = conversacion.get("propuesta_actual")
    if propuesta is None:
        conversacion = enviar_propuesta(
            cuenta_profesional.id,
            conversacion["id"],
            terminos,
        )
        propuesta = conversacion.get("propuesta_actual")
    elif (
        propuesta.get("autor_rol") != "especialista"
        or propuesta.get("estado") != "enviada"
        or any(
            propuesta.get(campo) != valor
            for campo, valor in terminos.items()
        )
    ):
        raise ValueError(
            "La propuesta vigente no coincide con los datos demo; "
            "ejecuta --reiniciar para recrearla."
        )
    if propuesta is None:
        raise LookupError("No se pudo crear la propuesta demo.")

    resultado = aceptar_propuesta(
        cuenta_cliente.id,
        conversacion["id"],
        propuesta["id"],
    )
    servicio = fn_consultar_contrato(resultado["servicio"]["id"])
    if datos["estado"] == "completado":
        servicio = _completar_servicio_chat_demo(
            servicio,
            cuenta_profesional,
            cuenta_cliente,
        )
    else:
        servicio = _asegurar_confirmacion_pendiente_demo(
            servicio,
            cuenta_profesional,
            datos["confirmaciones"],
        )
    print(f"Servicio demo {datos['estado']}: creado.")
    return servicio


def _asegurar_conversacion_interactiva_demo(
    cuenta_profesional,
    cuenta_cliente,
    especialista_id,
    datos,
):
    conversacion = iniciar_conversacion_demo(
        cuenta_cliente.id,
        especialista_id,
        datos["demo_id"],
    )
    if not any(
        mensaje.get("de") == "yo" and mensaje.get("tipo") == "mensaje"
        for mensaje in conversacion["mensajes"]
    ):
        enviar_mensaje(
            cuenta_cliente.id,
            conversacion["id"],
            datos["mensaje"],
        )
    if conversacion.get("es_demo"):
        raise ValueError(
            "La conversación interactiva debe estar vinculada a dos cuentas."
        )
    print("Conversación demo interactiva: lista para negociar.")
    return conversacion


def _actualizar_conversaciones_demo(conversaciones):
    registros = almacenamiento.cargar("mensajes")
    modificados = False
    for registro in registros:
        if (
            not isinstance(registro, dict)
            or registro.get("tipo") != "conversacion"
            or registro.get("demo_id") not in conversaciones
        ):
            continue
        cuenta_profesional, cuenta_cliente, especialista_id = conversaciones[
            registro["demo_id"]
        ]
        if set(registro.get("participantes", [])) != {
            cuenta_profesional.id,
            cuenta_cliente.id,
        }:
            raise ValueError(
                "Una conversación demo está asociada a cuentas ajenas; "
                "no se modificó."
            )
        perfil_profesional = cuenta_profesional.perfil
        perfil_cliente = cuenta_cliente.perfil
        valores = {
            "especialista_cuenta_id": cuenta_profesional.id,
            "especialista_id": especialista_id,
            "nombre": perfil_profesional["name"],
            "oficio": perfil_profesional["profession"],
            "ubicacion": perfil_profesional["city"],
            "foto": perfil_profesional.get("photoUrl", ""),
            "cliente_id": cuenta_cliente.id,
            "cliente_nombre": perfil_cliente["name"],
            "cliente_ciudad": perfil_cliente.get("city", ""),
            "cliente_foto": perfil_cliente.get("photoUrl", ""),
        }
        for campo, valor in valores.items():
            if registro.get(campo) != valor:
                registro[campo] = valor
                modificados = True
    if modificados:
        almacenamiento.guardar("mensajes", registros)


def cargar_demo(reiniciar=False):
    cuentas_demo = {}
    contrasenas = {}
    for clave, datos, _ in CUENTAS_DEMO:
        cuenta = fn_consultar_cuenta_por_email(datos["email"])
        _validar_cuenta_demo(cuenta, datos["profile"])
        cuentas_demo[clave] = cuenta
        if cuenta is None:
            contrasenas[datos["email"]] = _nueva_contrasena_demo()

    _validar_propiedad_conversaciones_demo(cuentas_demo)

    if reiniciar:
        for clave, datos, _ in CUENTAS_DEMO:
            cuenta = cuentas_demo[clave]
            if cuenta and _foto_perfil_existe(
                cuenta.perfil.get("photoUrl", "")
            ):
                datos["profile"]["photoUrl"] = cuenta.perfil["photoUrl"]
        _reiniciar_datos_demo(cuentas_demo)

    for clave, datos, _ in CUENTAS_DEMO:
        cuentas_demo[clave] = _guardar_cuenta_demo(
            datos,
            contrasenas.get(datos["email"]),
        )

    cuenta_profesional = cuentas_demo["profesional"]
    cuenta_cliente = cuentas_demo["cliente"]
    cuenta_profesional_interactivo = cuentas_demo["profesional_interactivo"]
    cuenta_cliente_interactivo = cuentas_demo["cliente_interactivo"]
    cuenta_profesional_secundario = cuentas_demo["profesional_secundario"]
    cuenta_cliente_secundario = cuentas_demo["cliente_secundario"]
    especialista_id = _id_especialista_demo(cuenta_profesional)
    especialista_interactivo_id = _id_especialista_demo(
        cuenta_profesional_interactivo
    )
    especialista_secundario_id = _id_especialista_demo(
        cuenta_profesional_secundario
    )

    servicios = {}
    for servicio in SERVICIOS_CHAT_DEMO:
        servicios[servicio["demo_id"]] = _asegurar_servicio_chat_demo(
            servicio,
            cuenta_profesional,
            cuenta_cliente,
            especialista_id,
        )

    demo_id_completado = next(
        datos["demo_id"]
        for datos in SERVICIOS_CHAT_DEMO
        if datos["estado"] == "completado"
    )
    servicio_completado = servicios[demo_id_completado]
    _asegurar_resena_chat_demo(servicio_completado, cuenta_cliente)

    _asegurar_conversacion_interactiva_demo(
        cuenta_profesional_interactivo,
        cuenta_cliente_interactivo,
        especialista_interactivo_id,
        CONVERSACIONES_INTERACTIVAS_DEMO[0],
    )
    _asegurar_conversacion_interactiva_demo(
        cuenta_profesional_secundario,
        cuenta_cliente_secundario,
        especialista_secundario_id,
        CONVERSACIONES_INTERACTIVAS_DEMO[1],
    )
    conversaciones_a_actualizar = {
        datos["demo_id"]: (
            cuenta_profesional,
            cuenta_cliente,
            especialista_id,
        )
        for datos in SERVICIOS_CHAT_DEMO
    }
    conversaciones_a_actualizar.update({
        CONVERSACIONES_INTERACTIVAS_DEMO[0]["demo_id"]: (
            cuenta_profesional_interactivo,
            cuenta_cliente_interactivo,
            especialista_interactivo_id,
        ),
        CONVERSACIONES_INTERACTIVAS_DEMO[1]["demo_id"]: (
            cuenta_profesional_secundario,
            cuenta_cliente_secundario,
            especialista_secundario_id,
        ),
    })
    _actualizar_conversaciones_demo(conversaciones_a_actualizar)

    print(
        "Carga demo terminada: 6 cuentas (3 clientes y 3 especialistas), "
        "3 servicios de chat y 2 conversaciones de contacto."
    )


def main():
    parser = argparse.ArgumentParser(
        description="Crea o reinicia las cuentas de demostración de WorkNet."
    )
    parser.add_argument(
        "--reiniciar",
        action="store_true",
        help=(
            "Recrea servicios y conversaciones demo sin borrar las cuentas "
            "ni modificar datos ajenos."
        ),
    )
    argumentos = parser.parse_args()
    try:
        cargar_demo(reiniciar=argumentos.reiniciar)
    except (ValueError, LookupError) as error:
        parser.exit(1, f"Error al cargar los datos demo: {error}\n")


if __name__ == "__main__":
    main()
