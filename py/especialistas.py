"""Consulta perfiles publicados y los relaciona con sus cuentas."""

import almacenamiento


def _cuenta_activa(cuenta):
    for campo in ("active", "activo", "is_active", "isActive", "enabled"):
        if cuenta.get(campo) is False:
            return False
    for campo in ("deleted", "eliminada", "disabled", "inactiva"):
        if cuenta.get(campo) is True:
            return False
    return cuenta.get("status", cuenta.get("estado")) not in (
        "inactive",
        "inactiva",
        "deleted",
        "eliminada",
        "suspended",
        "suspendida",
    )


def listar_especialistas(incluir_archivados=False):
    especialistas = almacenamiento.cargar("especialistas")
    cuentas = almacenamiento.cargar("cuentas")
    ids_especialistas_activos = [
            elemento.get("id", 0)
            for elemento in especialistas
            if (
                isinstance(elemento, dict)
                and type(elemento.get("id")) is int
                and not elemento.get("archived")
            )
    ]
    ultimo_id = max([10, *ids_especialistas_activos])
    resultados = [
        elemento
        for elemento in especialistas
        if isinstance(elemento, dict)
        and (incluir_archivados or not elemento.get("archived"))
    ]

    for cuenta in cuentas:
        if not isinstance(cuenta, dict):
            continue
        perfil = cuenta.get("profile")
        cuenta_id = cuenta.get("id")
        if not isinstance(perfil, dict):
            continue
        archivado = perfil.get("specialistArchived") is True
        if archivado and not incluir_archivados:
            continue
        if (
            type(cuenta_id) is not int
            or not _cuenta_activa(cuenta)
            or (
                perfil.get("accountType") != "specialist"
                and not (archivado and incluir_archivados)
            )
            or not perfil.get("name")
            or not perfil.get("profession")
            or not perfil.get("city")
        ):
            if not (archivado and incluir_archivados and type(cuenta_id) is int):
                continue
        acerca_de = perfil.get("about")
        if not isinstance(acerca_de, list):
            acerca_de = []
        descripcion = perfil.get("coverTitle") or next(
            (texto for texto in acerca_de if isinstance(texto, str) and texto.strip()),
            f"Servicios profesionales de {perfil.get('profession', '')}.",
        )
        resultados.append({
            "id": ultimo_id + cuenta_id,
            "nombre": perfil.get("name", ""),
            "profesion": perfil.get("profession", ""),
            "ciudad": perfil.get("city", ""),
            "tarifa": perfil.get("tarifa"),
            "descripcion": descripcion,
            "foto": perfil.get("photoUrl", ""),
            "perfil": perfil,
            "_cuenta_id": cuenta_id,
            "archived": archivado,
        })
    return resultados


def buscar_especialista(especialista_id, incluir_archivados=False):
    return next(
        (
            especialista
            for especialista in listar_especialistas(
                incluir_archivados=incluir_archivados
            )
            if especialista.get("id") == especialista_id
            and (incluir_archivados or not especialista.get("archived"))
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
