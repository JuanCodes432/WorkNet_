"""Consulta perfiles publicados y los relaciona con sus cuentas."""

import almacenamiento


def listar_especialistas():
    especialistas = almacenamiento.cargar("especialistas")
    cuentas = almacenamiento.cargar("cuentas")
    ultimo_id = max(
        (
            elemento.get("id", 0)
            for elemento in especialistas
            if isinstance(elemento, dict) and type(elemento.get("id")) is int
        ),
        default=0,
    )
    resultados = list(especialistas)

    for cuenta in cuentas:
        if not isinstance(cuenta, dict):
            continue
        perfil = cuenta.get("profile")
        cuenta_id = cuenta.get("id")
        tipo_cuenta = (
            perfil.get("accountType")
            if isinstance(perfil, dict)
            else None
        )
        if tipo_cuenta is None and isinstance(perfil, dict):
            tipo_cuenta = "specialist" if perfil.get("profession") else "client"
        if (
            type(cuenta_id) is not int
            or not isinstance(perfil, dict)
            or tipo_cuenta != "specialist"
            or not perfil.get("name")
            or not perfil.get("profession")
            or not perfil.get("city")
        ):
            continue
        acerca_de = perfil.get("about")
        if not isinstance(acerca_de, list):
            acerca_de = []
        descripcion = perfil.get("coverTitle") or next(
            (texto for texto in acerca_de if isinstance(texto, str) and texto.strip()),
            f"Servicios profesionales de {perfil['profession']}.",
        )
        resultados.append({
            "id": ultimo_id + cuenta_id,
            "nombre": perfil["name"],
            "profesion": perfil["profession"],
            "ciudad": perfil["city"],
            "descripcion": descripcion,
            "foto": perfil.get("photoUrl", ""),
            "perfil": perfil,
            "_cuenta_id": cuenta_id,
        })
    return resultados


def buscar_especialista(especialista_id):
    return next(
        (
            especialista
            for especialista in listar_especialistas()
            if especialista.get("id") == especialista_id
        ),
        None,
    )


def especialidad_publica(especialista):
    publico = {
        campo: valor
        for campo, valor in especialista.items()
        if not campo.startswith("_")
    }
    publico["puede_recibir_mensajes"] = especialista.get("_cuenta_id") is not None
    return publico
