"""Crea o reinicia las cuentas y reseñas de demostración de WorkNet."""

import argparse
from io import BytesIO
from getpass import getpass
import math
import struct
import sys
from types import SimpleNamespace
import zlib

from cuentas.cuenta_rutas import PROFILE_PHOTOS_DIR, _guardar_foto_perfil
from cuentas.cuenta_consulta import fn_consultar_cuenta_por_email
from cuentas.cuenta_gestion import (
    fn_crear_cuenta,
    fn_editar_perfil,
    fn_eliminar_cuenta,
)
from contratos import (
    fn_cambiar_estado_contrato,
    fn_crear_contrato,
    fn_eliminar_contrato,
    fn_historial_contratos,
    fn_modificar_contrato,
)
from contratos.contrato_consulta import fn_consultar_contrato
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
    fn_consultar_resenas_especialista,
    fn_crear_resena,
    fn_eliminar_resena,
    fn_modificar_resena,
)


PROFESIONAL = {
    "email": "leandro.montalvo.demo@example.com",
    "profile": {
        "accountType": "specialist",
        "name": "Leandro Montalvo Burbano",
        "profession": "Electricista residencial",
        "city": "Popayán, Cauca",
        "university": "SENA, Regional Cauca",
        "photoUrl": "/profile-photos/88bb943ffe924409893cb209059dd5e6.png",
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
    "email": "mariela.ceron.demo@example.com",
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
    "email": "especialista.interactivo.demo@example.com",
    "profile": {
        "accountType": "specialist",
        "name": "Dario Solano Demo",
        "profession": "Electricista residencial",
        "city": "Popayán, Cauca",
        "university": "SENA, Regional Cauca",
        "photoUrl": "/profile-photos/demo-interactivo-especialista.png",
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
    "email": "cliente.interactivo.demo@example.com",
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

CONVERSACION_INTERACTIVA_DEMO = {
    "demo_id": "worknet-cargar-demo-negociacion-interactiva",
    "mensaje": (
        "Hola, quisiera revisar una luminaria y un tomacorriente. "
        "¿Podemos acordar el alcance y el precio por este chat?"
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
)

AVATAR_SIZE = 512
AVATAR_FONDO = "#e3f4fc"
AVATAR_AZUL = "#2463eb"

RESENAS_DEMO = (
    (
        "Mariela Cerón Pino",
        "Instalación de lámpara LED",
        125000,
        "Montaje de una luminaria y comprobación del interruptor.",
        5,
        "Llegó a la hora acordada, protegió la mesa y dejó la lámpara funcionando. "
        "Me explicó la prueba final y recogió los empaques.",
    ),
    (
        "Nayra Pardo Salazar",
        "Cambio de tomacorriente y revisión del punto",
        95000,
        "Reemplazo del tomacorriente y revisión de la conexión.",
        5,
        "Encontró un contacto flojo que no había notado; el cambio quedó firme y "
        "el cobro fue exactamente el acordado.",
    ),
    (
        "Elkin Burbano Mera",
        "Revisión y ajuste de tablero eléctrico",
        160000,
        "Revisión del tablero y ajuste de una conexión.",
        4,
        "El tablero quedó revisado y el trabajo fue cuidadoso. La visita se retrasó "
        "unos veinte minutos; me habría servido un aviso antes de la hora pactada.",
    ),
    (
        "Lucía Samboní Vallejo",
        "Instalación de dos luminarias",
        190000,
        "Instalación de dos luminarias y verificación de interruptores.",
        5,
        "Instaló ambas luminarias con buen acabado y verificó los interruptores. "
        "Trato amable y dejó el pasillo limpio.",
    ),
    (
        "Tadeo Quintero Paz",
        "Diagnóstico de falla intermitente",
        110000,
        "Diagnóstico de una falla intermitente de iluminación.",
        4,
        "La falla quedó resuelta y agradecí que explicara cada paso. El diagnóstico "
        "tomó más tiempo del previsto, aunque el valor final fue claro.",
    ),
    (
        "Rocío Muñoz Quilindo",
        "Reemplazo de interruptor",
        80000,
        "Reemplazo del interruptor y prueba de funcionamiento.",
        5,
        "Cambió el interruptor sin dejar residuos y comprobó que encendiera bien. "
        "La comunicación antes de la visita fue excelente.",
    ),
    (
        "Gael Cerón Tovar",
        "Revisión de circuito de iluminación",
        135000,
        "Revisión del circuito y ajuste posterior de un interruptor.",
        3,
        "El circuito volvió a funcionar, pero hubo que coordinar otra visita para "
        "ajustar un detalle. Valoro que regresara; la revisión inicial pudo ser más completa.",
    ),
    (
        "Mara Zúñiga Burbano",
        "Mantenimiento preventivo de conexiones",
        145000,
        "Mantenimiento preventivo y comprobación de conexiones.",
        5,
        "Respondió rápido, llegó con los materiales acordados y probó todo antes "
        "de irse. La coordinación fue sencilla de principio a fin.",
    ),
)

SERVICIOS_CHAT_DEMO = (
    {
        "demo_id": "worknet-cargar-demo-servicio-pendiente",
        "servicio": "Instalación de iluminación LED",
        "alcance": "Instalar una luminaria y verificar el interruptor.",
        "precio": 150000,
        "fecha": "2026-12-05",
        "lugar": "Popayán, Cauca",
        "condiciones": "El cliente aporta la luminaria.",
        "mensaje": (
            "Quisiera coordinar la instalación y confirmar el funcionamiento "
            "del interruptor."
        ),
        "estado": "pendiente",
    },
    {
        "demo_id": "worknet-cargar-demo-servicio-completado",
        "servicio": "Revisión preventiva del tablero residencial",
        "alcance": (
            "Revisar conexiones visibles y comprobar el circuito de iluminación."
        ),
        "precio": 180000,
        "fecha": "2026-11-27",
        "lugar": "Popayán, Cauca",
        "condiciones": "La revisión no incluye cambio de piezas.",
        "mensaje": (
            "Necesito una revisión preventiva del tablero y una prueba del "
            "circuito de iluminación."
        ),
        "estado": "completado",
    },
)

IDS_CONVERSACIONES_DEMO = tuple(
    servicio["demo_id"] for servicio in SERVICIOS_CHAT_DEMO
) + (CONVERSACION_INTERACTIVA_DEMO["demo_id"],)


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


def _pedir_contrasena(tipo):
    if not sys.stdin.isatty():
        raise ValueError(
            "Ejecuta el script desde una terminal interactiva para ingresar "
            "las contraseñas de forma oculta."
        )
    contrasena = getpass(
        f"Contraseña demo para {tipo} (entrada oculta): "
    )
    confirmacion = getpass("Confirma la contraseña: ")
    if contrasena != confirmacion:
        raise ValueError("Las contraseñas ingresadas no coinciden.")
    if len(contrasena) < 12:
        raise ValueError("La contraseña debe tener al menos 12 caracteres.")
    return contrasena


def _validar_cuenta_demo(cuenta, perfil_esperado):
    if cuenta is None:
        return
    perfil_actual = cuenta.perfil
    if (
        perfil_actual.get("name") != perfil_esperado["name"]
        or perfil_actual.get("accountType") != perfil_esperado["accountType"]
    ):
        raise ValueError(
            "El correo demo ya pertenece a una cuenta con otro perfil; "
            "no se modificó."
        )


def _es_contrato_demo(contrato, especialista_id=None):
    return (
        contrato.especialista == PROFESIONAL["profile"]["name"]
        and (
            especialista_id is None
            or contrato.especialista_id in (None, especialista_id)
        )
        and any(
            contrato.cliente == cliente
            and contrato.servicio == servicio
            for cliente, servicio, _, _, _, _ in RESENAS_DEMO
        )
    )


def _reiniciar_datos_demo(cuentas_demo):
    cuenta_profesional = cuentas_demo["profesional"]
    especialista_id = (
        _id_especialista_demo(cuenta_profesional)
        if cuenta_profesional is not None
        else None
    )
    contratos_demo = [
        contrato
        for contrato in fn_historial_contratos()
        if _es_contrato_demo(contrato, especialista_id)
    ]
    conversaciones_demo = consultar_conversaciones_demo(
        IDS_CONVERSACIONES_DEMO
    )
    ids_conversacion = {conversacion["id"] for conversacion in conversaciones_demo}
    servicios_chat_demo = [
        contrato
        for contrato in fn_historial_contratos()
        if contrato.origen == "chat"
        and contrato.conversacion_id in ids_conversacion
    ]
    ids_contrato = {
        contrato.id for contrato in contratos_demo + servicios_chat_demo
    }
    resenas = fn_consultar_resenas_especialista(
        PROFESIONAL["profile"]["name"]
    )
    resenas_eliminadas = 0
    for resena in resenas:
        if resena.contrato_id in ids_contrato:
            fn_eliminar_resena(resena.id, resena.cliente)
            resenas_eliminadas += 1
    if resenas_eliminadas:
        print(f"Reseñas demo retiradas: {resenas_eliminadas}.")

    for contrato in contratos_demo:
        if contrato.estado != "eliminado":
            fn_eliminar_contrato(contrato.id)
    for contrato in servicios_chat_demo:
        fn_eliminar_servicio_demo_chat(
            contrato.id,
            contrato.conversacion_id,
        )
    if contratos_demo or servicios_chat_demo:
        print(
            "Servicios demo retirados: "
            f"{len(contratos_demo) + len(servicios_chat_demo)}."
        )

    conversaciones_eliminadas = eliminar_conversaciones_demo(
        IDS_CONVERSACIONES_DEMO
    )
    if conversaciones_eliminadas:
        print(
            "Conversaciones y propuestas demo eliminadas: "
            f"{conversaciones_eliminadas}."
        )

    for cuenta in cuentas_demo.values():
        if cuenta is not None:
            fn_eliminar_cuenta(cuenta.id)
    if any(cuenta is not None for cuenta in cuentas_demo.values()):
        print("Cuentas demo anteriores: eliminadas.")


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


def _buscar_contrato_demo(cliente, servicio, especialista_id):
    contratos = [
        contrato
        for contrato in fn_historial_contratos()
        if contrato.estado != "eliminado"
        and contrato.especialista == PROFESIONAL["profile"]["name"]
        and contrato.especialista_id in (None, especialista_id)
        and contrato.cliente == cliente
        and contrato.servicio == servicio
    ]
    if len(contratos) > 1:
        raise ValueError(
            f"Hay contratos duplicados para el servicio demo '{servicio}'."
        )
    return contratos[0] if contratos else None


def _asegurar_contrato(
    cliente,
    servicio,
    precio,
    descripcion,
    especialista_id,
    cliente_id,
):
    contrato = _buscar_contrato_demo(
        cliente,
        servicio,
        especialista_id,
    )
    if contrato is None:
        contrato = fn_crear_contrato(
            cliente,
            PROFESIONAL["profile"]["name"],
            servicio,
            precio,
            descripcion,
            p_cliente_id=cliente_id,
            p_estado="pendiente",
            p_especialista_id=especialista_id,
        )
        print(f"Contrato demo '{servicio}': creado.")

    if contrato.estado not in ("pendiente", "activo", "completado"):
        raise ValueError(
            f"El contrato demo '{servicio}' está '{contrato.estado}'; "
            "ejecuta --reiniciar para recrearlo."
        )
    if contrato.precio != precio or contrato.descripcion != descripcion:
        contrato = fn_modificar_contrato(
            contrato.id,
            p_precio=precio,
            p_descripcion=descripcion,
        )
    if contrato.estado == "pendiente":
        contrato = fn_cambiar_estado_contrato(contrato.id, "activo")
    if contrato.estado == "activo":
        contrato = fn_cambiar_estado_contrato(contrato.id, "completado")
    if contrato.estado == "completado":
        print(f"Contrato demo '{servicio}': completado.")
    return contrato


def _asegurar_resena(contrato, cliente, calificacion, comentario):
    resenas = [
        resena
        for resena in fn_consultar_resenas_especialista(
            PROFESIONAL["profile"]["name"]
        )
        if resena.contrato_id == contrato.id
    ]
    if len(resenas) > 1:
        raise ValueError(
            f"El contrato demo {contrato.id} ya tiene reseñas duplicadas."
        )
    if not resenas:
        fn_crear_resena(contrato.id, cliente, calificacion, comentario)
        print(f"Reseña demo para '{contrato.servicio}': creada.")
        return

    resena = resenas[0]
    if resena.cliente != cliente:
        raise ValueError(
            f"La reseña del contrato demo {contrato.id} tiene otro autor."
        )
    if (
        resena.calificacion != calificacion
        or resena.comentario != comentario
    ):
        fn_modificar_resena(
            resena.id,
            cliente,
            p_calificacion=calificacion,
            p_comentario=comentario,
        )
        print(f"Reseña demo para '{contrato.servicio}': actualizada.")
    else:
        print(f"Reseña demo para '{contrato.servicio}': ya existe; omitida.")


def _buscar_servicio_chat_demo(conversacion_id):
    servicios = [
        contrato
        for contrato in fn_historial_contratos()
        if contrato.estado != "eliminado"
        and contrato.origen == "chat"
        and contrato.conversacion_id == conversacion_id
    ]
    if len(servicios) > 1:
        raise ValueError("La conversación demo tiene servicios duplicados.")
    return servicios[0] if servicios else None


def _asegurar_confirmacion_pendiente_demo(contrato, cuenta_profesional):
    cantidad_confirmaciones = sum((
        bool(contrato.confirmacion_cliente_fecha),
        bool(contrato.confirmacion_especialista_fecha),
    ))
    if cantidad_confirmaciones == 0:
        confirmar_finalizacion_servicio(
            cuenta_profesional.id,
            contrato.id,
        )
    elif cantidad_confirmaciones > 1:
        raise ValueError(
            "El servicio demo pendiente debe tener una sola confirmación."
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
        )
    print(f"Servicio demo {datos['estado']}: creado.")
    return servicio


def _asegurar_conversacion_interactiva_demo(
    cuenta_profesional,
    cuenta_cliente,
    especialista_id,
):
    conversacion = iniciar_conversacion_demo(
        cuenta_cliente.id,
        especialista_id,
        CONVERSACION_INTERACTIVA_DEMO["demo_id"],
    )
    if not any(
        mensaje.get("de") == "yo" and mensaje.get("tipo") == "mensaje"
        for mensaje in conversacion["mensajes"]
    ):
        enviar_mensaje(
            cuenta_cliente.id,
            conversacion["id"],
            CONVERSACION_INTERACTIVA_DEMO["mensaje"],
        )
    if conversacion.get("es_demo"):
        raise ValueError(
            "La conversación interactiva debe estar vinculada a dos cuentas."
        )
    print("Conversación demo interactiva: lista para negociar.")
    return conversacion


def cargar_demo(reiniciar=False):
    cuentas_demo = {}
    contrasenas = {}
    for clave, datos, tipo in CUENTAS_DEMO:
        cuenta = fn_consultar_cuenta_por_email(datos["email"])
        _validar_cuenta_demo(cuenta, datos["profile"])
        cuentas_demo[clave] = cuenta
        if reiniciar or cuenta is None:
            contrasenas[datos["email"]] = _pedir_contrasena(tipo)

    if reiniciar:
        for clave, datos, _ in CUENTAS_DEMO:
            cuenta = cuentas_demo[clave]
            if cuenta and _foto_perfil_existe(
                cuenta.perfil.get("photoUrl", "")
            ):
                datos["profile"]["photoUrl"] = cuenta.perfil["photoUrl"]
        _reiniciar_datos_demo(cuentas_demo)
        cuentas_demo = dict.fromkeys(cuentas_demo)

    for clave, datos, _ in CUENTAS_DEMO:
        cuentas_demo[clave] = _guardar_cuenta_demo(
            datos,
            contrasenas.get(datos["email"]),
        )

    cuenta_profesional = cuentas_demo["profesional"]
    cuenta_cliente = cuentas_demo["cliente"]
    cuenta_profesional_interactivo = cuentas_demo["profesional_interactivo"]
    cuenta_cliente_interactivo = cuentas_demo["cliente_interactivo"]
    especialista_id = _id_especialista_demo(cuenta_profesional)
    especialista_interactivo_id = _id_especialista_demo(
        cuenta_profesional_interactivo
    )

    for (
        cliente,
        servicio,
        precio,
        descripcion,
        calificacion,
        comentario,
    ) in RESENAS_DEMO:
        contrato = _asegurar_contrato(
            cliente,
            servicio,
            precio,
            descripcion,
            especialista_id,
            cuenta_cliente.id if cliente == CLIENTE["profile"]["name"] else None,
        )
        _asegurar_resena(contrato, cliente, calificacion, comentario)

    for servicio in SERVICIOS_CHAT_DEMO:
        _asegurar_servicio_chat_demo(
            servicio,
            cuenta_profesional,
            cuenta_cliente,
            especialista_id,
        )

    _asegurar_conversacion_interactiva_demo(
        cuenta_profesional_interactivo,
        cuenta_cliente_interactivo,
        especialista_interactivo_id,
    )

    print(
        "Carga demo terminada: 4 cuentas, 8 reseñas, 2 servicios negociados "
        "y 1 conversación interactiva."
    )


def main():
    parser = argparse.ArgumentParser(
        description="Crea o reinicia las cuentas de demostración de WorkNet."
    )
    parser.add_argument(
        "--reiniciar",
        action="store_true",
        help="Elimina los datos demo identificados y los vuelve a crear.",
    )
    argumentos = parser.parse_args()
    try:
        cargar_demo(reiniciar=argumentos.reiniciar)
    except (ValueError, LookupError) as error:
        parser.exit(1, f"Error al cargar los datos demo: {error}\n")


if __name__ == "__main__":
    main()
