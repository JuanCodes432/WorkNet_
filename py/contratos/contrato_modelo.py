from datetime import datetime


class Contrato:
    def __init__(
        self,
        p_id,
        p_cliente,
        p_especialista,
        p_servicio,
        p_precio,
        p_descripcion="",
        p_estado="activo",
        p_fecha_creacion=None,
        p_cliente_id=None,
        p_fecha_acordada=None,
        p_fecha_actualizacion=None,
        p_especialista_id=None,
        p_origen="anterior",
        p_conversacion_id=None,
        p_propuesta_id=None,
        p_fecha_aceptacion=None,
        p_fecha_finalizacion=None,
        p_lugar="",
        p_condiciones="",
        p_informe=None,
        p_confirmacion_cliente_por=None,
        p_confirmacion_cliente_fecha=None,
        p_confirmacion_especialista_por=None,
        p_confirmacion_especialista_fecha=None,
        p_confirmaciones_legadas=False,
    ):
        self.id = p_id
        self.cliente = p_cliente
        self.cliente_id = p_cliente_id
        self.especialista = p_especialista
        self.especialista_id = p_especialista_id
        self.servicio = p_servicio
        self.precio = p_precio
        self.descripcion = p_descripcion
        self.estado = p_estado
        self.fecha_creacion = p_fecha_creacion or datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        self.fecha_acordada = p_fecha_acordada
        self.fecha_actualizacion = (
            p_fecha_actualizacion or self.fecha_creacion
        )
        self.origen = p_origen
        self.conversacion_id = p_conversacion_id
        self.propuesta_id = p_propuesta_id
        self.fecha_aceptacion = p_fecha_aceptacion
        self.fecha_finalizacion = p_fecha_finalizacion
        self.lugar = p_lugar
        self.condiciones = p_condiciones
        self.informe = p_informe
        self.confirmacion_cliente_por = p_confirmacion_cliente_por
        self.confirmacion_cliente_fecha = p_confirmacion_cliente_fecha
        self.confirmacion_especialista_por = p_confirmacion_especialista_por
        self.confirmacion_especialista_fecha = (
            p_confirmacion_especialista_fecha
        )
        self.confirmaciones_legadas = p_confirmaciones_legadas

    def a_diccionario(self):
        return {
            "id": self.id,
            "cliente": self.cliente,
            "cliente_id": self.cliente_id,
            "especialista": self.especialista,
            "especialista_id": self.especialista_id,
            "servicio": self.servicio,
            "precio": self.precio,
            "descripcion": self.descripcion,
            "estado": self.estado,
            "fecha_creacion": self.fecha_creacion,
            "fecha_acordada": self.fecha_acordada,
            "fecha_actualizacion": self.fecha_actualizacion,
            "origen": self.origen,
            "conversacion_id": self.conversacion_id,
            "propuesta_id": self.propuesta_id,
            "fecha_aceptacion": self.fecha_aceptacion,
            "fecha_finalizacion": self.fecha_finalizacion,
            "lugar": self.lugar,
            "condiciones": self.condiciones,
            "informe": self.informe,
            "confirmacion_cliente_por": self.confirmacion_cliente_por,
            "confirmacion_cliente_fecha": self.confirmacion_cliente_fecha,
            "confirmacion_especialista_por": (
                self.confirmacion_especialista_por
            ),
            "confirmacion_especialista_fecha": (
                self.confirmacion_especialista_fecha
            ),
            "confirmaciones_legadas": self.confirmaciones_legadas,
        }

    @classmethod
    def desde_diccionario(cls, datos):
        return cls(
            datos["id"],
            datos["cliente"],
            datos["especialista"],
            datos["servicio"],
            datos["precio"],
            datos.get("descripcion", ""),
            datos.get("estado", "activo"),
            datos.get("fecha_creacion"),
            datos.get("cliente_id"),
            datos.get("fecha_acordada"),
            datos.get("fecha_actualizacion"),
            datos.get("especialista_id"),
            datos.get("origen", "anterior"),
            datos.get("conversacion_id"),
            datos.get("propuesta_id"),
            datos.get("fecha_aceptacion"),
            datos.get("fecha_finalizacion"),
            datos.get("lugar", ""),
            datos.get("condiciones", ""),
            datos.get("informe"),
            datos.get("confirmacion_cliente_por"),
            datos.get("confirmacion_cliente_fecha"),
            datos.get("confirmacion_especialista_por"),
            datos.get("confirmacion_especialista_fecha"),
            datos.get("confirmaciones_legadas", False),
        )
