import almacenamiento
from especialistas import buscar_especialista
from .contrato_modelo import Contrato


def fn_historial_contratos():
    registros = almacenamiento.cargar("contratos")
    modificados = False
    for datos in registros:
        if (
            datos.get("origen") != "chat"
            or datos.get("estado") != "completado"
        ):
            continue
        informe = datos.get("informe")
        if not isinstance(informe, dict):
            informe = {}
        fecha_legada = (
            datos.get("fecha_finalizacion")
            or informe.get("fecha_finalizacion")
            or datos.get("fecha_actualizacion")
            or datos.get("fecha_creacion")
        )
        if not fecha_legada:
            continue
        especialista = buscar_especialista(
            datos.get("especialista_id"),
            incluir_archivados=True,
        )
        confirmaciones = (
            (
                "confirmacion_cliente_por",
                datos.get("cliente_id"),
                "confirmacion_cliente_fecha",
            ),
            (
                "confirmacion_especialista_por",
                especialista.get("_cuenta_id") if especialista else None,
                "confirmacion_especialista_fecha",
            ),
        )
        migrada = False
        for campo_actor, actor, campo_fecha in confirmaciones:
            if datos.get(campo_fecha) is None:
                datos[campo_fecha] = fecha_legada
                migrada = True
            if datos.get(campo_actor) is None and actor is not None:
                datos[campo_actor] = actor
                migrada = True
        if datos.get("fecha_finalizacion") is None:
            datos["fecha_finalizacion"] = fecha_legada
            migrada = True
        if migrada:
            datos["confirmaciones_legadas"] = True
            modificados = True
    if modificados:
        almacenamiento.guardar("contratos", registros)
    return [
        Contrato.desde_diccionario(datos)
        for datos in registros
    ]
