"""Retira u oculta perfiles profesionales sin eliminar sus historiales."""

import argparse
import json
import re
import unicodedata
from pathlib import Path

import almacenamiento


_ARCHIVOS = {
    "cuentas": ("cuentas.json", list),
    "especialistas": ("especialistas.json", list),
    "contratos": ("contratos.json", list),
    "resenas": ("resenas.json", list),
    "mensajes": ("mensajes.json", list),
}
_CAMPOS_OBLIGATORIOS = {
    "cuentas": ("name", "profession", "city"),
    "especialistas": ("nombre", "profesion", "ciudad"),
}
_ESTADOS_INACTIVOS = {
    "inactive",
    "inactiva",
    "deleted",
    "eliminada",
    "suspended",
    "suspendida",
}


def _leer_datos():
    datos = {}
    for nombre, (archivo, tipo) in _ARCHIVOS.items():
        ruta = Path(almacenamiento.DATA_DIR) / archivo
        if not ruta.exists():
            datos[nombre] = []
            continue
        with ruta.open("r", encoding="utf-8") as fuente:
            contenido = json.load(fuente)
        if not isinstance(contenido, tipo):
            raise ValueError(f"El archivo {archivo} no tiene el formato esperado.")
        datos[nombre] = contenido
    return datos


def _cuenta_activa(cuenta):
    for campo in ("active", "activo", "is_active", "isActive", "enabled"):
        if cuenta.get(campo) is False:
            return False
    for campo in ("deleted", "eliminada", "disabled", "inactiva"):
        if cuenta.get(campo) is True:
            return False
    estado = cuenta.get("status", cuenta.get("estado"))
    return not (
        isinstance(estado, str)
        and estado.strip().lower() in _ESTADOS_INACTIVOS
    )


def _normalizar_nombre(nombre):
    texto = unicodedata.normalize("NFKD", nombre.casefold())
    texto = "".join(caracter for caracter in texto if not unicodedata.combining(caracter))
    return re.findall(r"[a-z0-9]+", texto)


def _son_duplicados(nombre_a, nombre_b):
    palabras_a = _normalizar_nombre(nombre_a)
    palabras_b = _normalizar_nombre(nombre_b)
    conjunto_a = set(palabras_a)
    conjunto_b = set(palabras_b)
    if not palabras_a or not palabras_b:
        return False
    if conjunto_a == conjunto_b:
        return True
    menor, mayor = sorted((conjunto_a, conjunto_b), key=len)
    return (
        len(menor) >= 2
        and palabras_a[0] == palabras_b[0]
        and menor.issubset(mayor)
    )


def _cuenta_asociada(especialista, cuentas_por_id):
    cuenta_id = next(
        (
            especialista.get(campo)
            for campo in ("_cuenta_id", "cuenta_id", "account_id", "accountId")
            if especialista.get(campo) is not None
        ),
        None,
    )
    cuenta = cuentas_por_id.get(cuenta_id)
    return cuenta_id, cuenta


def _obtener_candidatos(datos):
    especialistas = datos["especialistas"]
    cuentas_por_id = {
        cuenta.get("id"): cuenta
        for cuenta in datos["cuentas"]
        if isinstance(cuenta, dict) and type(cuenta.get("id")) is int
    }
    offset = max(
        [
            10,
            *(
                especialista.get("id", 0)
                for especialista in especialistas
                if isinstance(especialista, dict)
                and type(especialista.get("id")) is int
                and not especialista.get("archived")
            ),
        ]
    )
    candidatos = []

    for especialista in especialistas:
        if not isinstance(especialista, dict) or type(especialista.get("id")) is not int:
            continue
        cuenta_id, cuenta = _cuenta_asociada(especialista, cuentas_por_id)
        candidatos.append({
            "id": especialista["id"],
            "fuente": "especialistas",
            "registro": especialista,
            "perfil": especialista,
            "cuenta_id": cuenta_id,
            "cuenta": cuenta,
            "nombre": especialista.get("nombre", ""),
            "activo": cuenta is not None and _cuenta_activa(cuenta),
            "tipo_explicito": True,
            "tipo_bug": False,
        })

    for cuenta in datos["cuentas"]:
        if not isinstance(cuenta, dict) or type(cuenta.get("id")) is not int:
            continue
        perfil = cuenta.get("profile")
        if not isinstance(perfil, dict):
            continue
        tipo = perfil.get("accountType")
        tipo_bug = tipo is None and bool(str(perfil.get("profession", "")).strip())
        if tipo != "specialist" and not tipo_bug and not perfil.get("specialistArchived"):
            continue
        candidatos.append({
            "id": offset + cuenta["id"],
            "fuente": "cuentas",
            "registro": cuenta,
            "perfil": perfil,
            "cuenta_id": cuenta["id"],
            "cuenta": cuenta,
            "nombre": perfil.get("name", ""),
            "activo": _cuenta_activa(cuenta),
            "tipo_explicito": tipo == "specialist",
            "tipo_bug": tipo_bug,
        })
    return candidatos


def _interacciones_por_perfil(candidatos, datos):
    contratos = datos["contratos"]
    resenas = datos["resenas"]
    mensajes = datos["mensajes"]
    resultado = {}

    for candidato in candidatos:
        perfil_id = candidato["id"]
        cuenta_id = candidato["cuenta_id"]
        nombre = " ".join(_normalizar_nombre(candidato["nombre"]))
        contratos_perfil = [
            contrato
            for contrato in contratos
            if isinstance(contrato, dict)
            and (
                contrato.get("especialista_id") == perfil_id
                or (
                    contrato.get("especialista_id") is None
                    and " ".join(_normalizar_nombre(
                        str(contrato.get("especialista", ""))
                    )) == nombre
                )
            )
        ]
        ids_contratos = {
            contrato.get("id")
            for contrato in contratos_perfil
            if contrato.get("id") is not None
        }
        resenas_perfil = [
            resena
            for resena in resenas
            if isinstance(resena, dict)
            and (
                resena.get("contrato_id") in ids_contratos
                or " ".join(_normalizar_nombre(
                    str(resena.get("especialista", ""))
                )) == nombre
            )
        ]
        conversaciones_perfil = [
            conversacion
            for conversacion in mensajes
            if isinstance(conversacion, dict)
            and conversacion.get("tipo") == "conversacion"
            and (
                conversacion.get("especialista_id") == perfil_id
                or (
                    cuenta_id is not None
                    and conversacion.get("especialista_cuenta_id") == cuenta_id
                )
                or (
                    nombre
                    and " ".join(_normalizar_nombre(
                        str(conversacion.get("especialista", ""))
                    )) == nombre
                )
            )
        ]
        resultado[perfil_id] = {
            "servicios": len(contratos_perfil),
            "resenas": len(resenas_perfil),
            "conversaciones": len(conversaciones_perfil),
        }
    return resultado


def _miembro_canonico(grupo, interacciones):
    return max(
        grupo,
        key=lambda candidato: (
            sum(interacciones[candidato["id"]].values()) > 0,
            candidato["tipo_explicito"],
            candidato["activo"],
            candidato["cuenta"] is not None,
            len(_normalizar_nombre(candidato["nombre"])),
            -candidato["id"],
        ),
    )


def _ids_duplicados(candidatos, interacciones):
    grupos = []
    for candidato in candidatos:
        campo_archivado = (
            "archived"
            if candidato["fuente"] == "especialistas"
            else "specialistArchived"
        )
        if candidato["perfil"].get(campo_archivado) is True or not candidato["nombre"]:
            continue
        grupo = next(
            (
                grupo
                for grupo in grupos
                if any(
                    _son_duplicados(candidato["nombre"], otro["nombre"])
                    for otro in grupo
                )
            ),
            None,
        )
        if grupo is None:
            grupos.append([candidato])
        else:
            grupo.append(candidato)

    secundarios = set()
    for grupo in grupos:
        if len(grupo) < 2:
            continue
        canonico = _miembro_canonico(grupo, interacciones)
        secundarios.update(
            candidato["id"]
            for candidato in grupo
            if candidato["id"] != canonico["id"]
        )
    return secundarios


def _referencias_a_perfiles(datos):
    return {
        registro.get("especialista_id")
        for coleccion in ("contratos", "mensajes")
        for registro in datos[coleccion]
        if isinstance(registro, dict)
        and type(registro.get("especialista_id")) is int
    }


def _perfiles_archivados_sin_registro(datos, candidatos):
    static_ids = {
        candidato["id"]
        for candidato in candidatos
        if candidato["fuente"] == "especialistas"
    }
    dynamic_ids = {
        candidato["id"]
        for candidato in candidatos
        if candidato["fuente"] == "cuentas"
    }
    missing_ids = (
        _referencias_a_perfiles(datos) - static_ids - dynamic_ids
    )
    offset = max(
        [
            10,
            *(
                candidato["id"]
                for candidato in candidatos
                if candidato["fuente"] == "especialistas"
                and candidato["perfil"].get("archived") is not True
            ),
        ]
    )
    cuentas_por_id = {
        cuenta.get("id"): cuenta
        for cuenta in datos["cuentas"]
        if isinstance(cuenta, dict) and type(cuenta.get("id")) is int
    }
    tombstones = {}

    for perfil_id in missing_ids:
        conversaciones = [
            registro
            for registro in datos["mensajes"]
            if isinstance(registro, dict)
            and registro.get("tipo") == "conversacion"
            and registro.get("especialista_id") == perfil_id
        ]
        contratos = [
            registro
            for registro in datos["contratos"]
            if isinstance(registro, dict)
            and registro.get("especialista_id") == perfil_id
        ]
        conversacion = next(iter(conversaciones), {})
        contrato = next(iter(contratos), {})
        cuenta_id = perfil_id - offset
        cuenta_id = cuenta_id if cuenta_id in cuentas_por_id else None
        tombstones[perfil_id] = {
            "id": perfil_id,
            "nombre": (
                conversacion.get("nombre")
                or contrato.get("especialista")
                or f"Perfil archivado {perfil_id}"
            ),
            "profesion": conversacion.get("oficio") or "No disponible",
            "ciudad": conversacion.get("ubicacion") or "No disponible",
            "descripcion": "",
            "archived": True,
            **({"_cuenta_id": cuenta_id} if cuenta_id is not None else {}),
        }
    return tombstones


def _campos_obligatorios_vacios(candidato):
    campos = _CAMPOS_OBLIGATORIOS[candidato["fuente"]]
    return any(
        not str(candidato["perfil"].get(campo, "")).strip()
        for campo in campos
    )


def _crear_plan(datos):
    candidatos = _obtener_candidatos(datos)
    interacciones = _interacciones_por_perfil(candidatos, datos)
    duplicados = _ids_duplicados(candidatos, interacciones)
    tombstones = _perfiles_archivados_sin_registro(datos, candidatos)
    decisiones = {}

    for candidato in candidatos:
        campo_archivado = (
            "archived"
            if candidato["fuente"] == "especialistas"
            else "specialistArchived"
        )
        if candidato["perfil"].get(campo_archivado) is True:
            continue
        motivos = []
        if candidato["fuente"] == "especialistas":
            if candidato["cuenta"] is None:
                motivos.append("sin_cuenta_asociada")
            elif not candidato["activo"]:
                motivos.append("cuenta_inactiva")
        if _campos_obligatorios_vacios(candidato):
            motivos.append("datos_obligatorios_vacios")
        if candidato["tipo_bug"]:
            motivos.append("perfil_legacy_sin_tipo_explicito")
        if candidato["id"] in duplicados:
            motivos.append("duplicado")

        if motivos:
            usado = any(interacciones[candidato["id"]].values())
            decisiones[candidato["id"]] = {
                "accion": "archivar" if usado else "eliminar",
                "motivos": motivos,
                "fuente": candidato["fuente"],
                "interacciones": interacciones[candidato["id"]],
                "cuenta_id": candidato["cuenta_id"],
            }

    for perfil_id in tombstones:
        decisiones[perfil_id] = {
            "accion": "archivar",
            "motivos": ["referencia_historica_sin_perfil"],
            "fuente": "especialistas",
            "interacciones": {"servicios": 0, "resenas": 0, "conversaciones": 0},
            "cuenta_id": tombstones[perfil_id].get("_cuenta_id"),
        }

    return {
        "decisiones": decisiones,
        "candidatos": candidatos,
        "interacciones": interacciones,
        "tombstones": tombstones,
    }


def _aplicar_plan(datos, plan):
    cuentas = {
        cuenta.get("id"): dict(cuenta)
        for cuenta in datos["cuentas"]
        if isinstance(cuenta, dict)
    }
    especialistas = []

    for especialista in datos["especialistas"]:
        if not isinstance(especialista, dict):
            especialistas.append(especialista)
            continue
        decision = plan["decisiones"].get(especialista.get("id"))
        if decision is None:
            especialistas.append(especialista)
        elif decision["accion"] == "archivar":
            especialistas.append({**especialista, "archived": True})
    especialistas.extend(
        plan["tombstones"][perfil_id]
        for perfil_id in sorted(plan["tombstones"])
    )

    for candidato in plan["candidatos"]:
        decision = plan["decisiones"].get(candidato["id"])
        if decision is None or candidato["fuente"] != "cuentas":
            continue
        cuenta = cuentas[candidato["cuenta_id"]]
        perfil = dict(cuenta.get("profile", {}))
        if decision["accion"] == "archivar":
            perfil["specialistArchived"] = True
            if candidato["tipo_bug"]:
                perfil["accountType"] = "client"
        else:
            perfil["accountType"] = "client"
            perfil.pop("specialistArchived", None)
        cuenta["profile"] = perfil

    cuentas_finales = [
        cuentas.get(cuenta.get("id"), cuenta)
        if isinstance(cuenta, dict)
        else cuenta
        for cuenta in datos["cuentas"]
    ]
    return cuentas_finales, especialistas


def _verificar_referencias(datos, cuentas, especialistas):
    static_ids = {
        especialista.get("id")
        for especialista in especialistas
        if isinstance(especialista, dict)
        and type(especialista.get("id")) is int
    }
    offset = max(
        [
            10,
            *(
                especialista.get("id", 0)
                for especialista in especialistas
                if (
                    isinstance(especialista, dict)
                    and type(especialista.get("id")) is int
                    and not especialista.get("archived")
                )
            ),
        ]
    )
    dynamic_ids = {
        offset + cuenta.get("id")
        for cuenta in cuentas
        if isinstance(cuenta, dict)
        and type(cuenta.get("id")) is int
        and isinstance(cuenta.get("profile"), dict)
        and (
            cuenta["profile"].get("accountType") == "specialist"
            or cuenta["profile"].get("specialistArchived") is True
        )
    }
    ids_disponibles = static_ids | dynamic_ids
    referencias = _referencias_a_perfiles(datos)
    huerfanos = referencias - ids_disponibles
    if huerfanos:
        raise ValueError(
            "Hay referencias a perfiles profesionales que no se pueden "
            "resolver; no se modificaron los datos."
        )


def limpiar_perfiles(simular=False):
    datos = _leer_datos()
    plan = _crear_plan(datos)
    cuentas, especialistas = _aplicar_plan(datos, plan)
    _verificar_referencias(datos, cuentas, especialistas)

    if not simular and plan["decisiones"]:
        almacenamiento.guardar_varios({
            "cuentas": cuentas,
            "especialistas": especialistas,
        })
    return plan


def _imprimir_plan(plan, simular):
    accion = "simulación" if simular else "resultado"
    print(f"Limpieza de perfiles ({accion}):")
    for tipo in ("eliminar", "archivar"):
        ids = sorted(
            perfil_id
            for perfil_id, decision in plan["decisiones"].items()
            if decision["accion"] == tipo
        )
        etiqueta = "Eliminaría" if simular and tipo == "eliminar" else (
            "Archivaría" if simular else (
                "Eliminados" if tipo == "eliminar" else "Archivados"
            )
        )
        print(f"{etiqueta} IDs: {', '.join(map(str, ids)) if ids else 'ninguno'}")


def main():
    parser = argparse.ArgumentParser(
        description="Limpia perfiles profesionales sin borrar historiales."
    )
    parser.add_argument(
        "--simular",
        action="store_true",
        help="Muestra las acciones sin modificar los datos.",
    )
    argumentos = parser.parse_args()
    try:
        plan = limpiar_perfiles(simular=argumentos.simular)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        parser.exit(1, f"Error al limpiar perfiles: {error}\n")
    _imprimir_plan(plan, argumentos.simular)


if __name__ == "__main__":
    main()
