import contextlib
from io import StringIO
from pathlib import Path
import secrets
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import almacenamiento
import cargar_demo
from api import create_app
from contratos import fn_crear_contrato, fn_historial_contratos
from contratos.contrato_gestion import (
    ConflictoEstadoError,
    fn_generar_informe_chat,
)
from mensajes import (
    aceptar_propuesta,
    consultar_conversaciones_demo,
    enviar_propuesta,
    iniciar_conversacion_demo,
)
from resenas import fn_consultar_resenas_especialista
from cuentas.cuenta_gestion import fn_crear_cuenta


class CargarDemoTests(unittest.TestCase):
    def setUp(self):
        self.directorio_temporal = tempfile.TemporaryDirectory()
        raiz_temporal = Path(self.directorio_temporal.name)
        self.fotos = raiz_temporal / "profile-photos"
        self.fotos.mkdir()
        self.data_patcher = patch(
            "almacenamiento.DATA_DIR",
            raiz_temporal / "data",
        )
        self.fotos_patcher = patch("cargar_demo.PROFILE_PHOTOS_DIR", self.fotos)
        self.data_patcher.start()
        self.fotos_patcher.start()
        self.addCleanup(self.data_patcher.stop)
        self.addCleanup(self.fotos_patcher.stop)
        self.addCleanup(self.directorio_temporal.cleanup)
        self.contrasenas_usadas = []
        self.contrasenas_por_tipo = {}
        self.foto_numero = 0
        self.foto_patcher = patch(
            "cargar_demo._guardar_foto_perfil",
            side_effect=self.guardar_foto_temporal,
        )
        self.foto_patcher.start()
        self.addCleanup(self.foto_patcher.stop)

    def guardar_foto_temporal(self, archivo):
        self.foto_numero += 1
        nombre = f"avatar-demo-{self.foto_numero}.png"
        (self.fotos / nombre).write_bytes(archivo.stream.read())
        return f"/profile-photos/{nombre}", nombre

    def nueva_contrasena_prueba(self, tipo):
        contrasena = secrets.token_urlsafe(20)
        self.contrasenas_usadas.append(contrasena)
        self.contrasenas_por_tipo[tipo] = contrasena
        return contrasena

    def cargar(self, reiniciar=False):
        salida = StringIO()
        with (
            patch(
                "cargar_demo._pedir_contrasena",
                side_effect=self.nueva_contrasena_prueba,
            ),
            contextlib.redirect_stdout(salida),
        ):
            cargar_demo.cargar_demo(reiniciar=reiniciar)
        return salida.getvalue()

    def cuentas_guardadas(self):
        return almacenamiento.cargar("cuentas")

    def servicios_activos(self):
        return [
            contrato
            for contrato in fn_historial_contratos()
            if contrato.estado != "eliminado"
        ]

    def resenas_guardadas(self):
        return fn_consultar_resenas_especialista(
            cargar_demo.PROFESIONAL["profile"]["name"]
        )

    def conversaciones_demo(self):
        return consultar_conversaciones_demo(
            cargar_demo.IDS_CONVERSACIONES_DEMO
        )

    def test_crea_servicios_chat_y_conserva_ocho_resenas_con_promedio_45(self):
        salida = self.cargar()

        servicios_chat = [
            contrato
            for contrato in self.servicios_activos()
            if contrato.origen == "chat"
        ]
        resenas = self.resenas_guardadas()
        self.assertEqual(len(self.cuentas_guardadas()), 4)
        self.assertEqual(len(servicios_chat), 2)
        self.assertCountEqual(
            [contrato.estado for contrato in servicios_chat],
            ["pendiente", "completado"],
        )
        servicio_pendiente = next(
            contrato
            for contrato in servicios_chat
            if contrato.estado == "pendiente"
        )
        servicio_completado = next(
            contrato
            for contrato in servicios_chat
            if contrato.estado == "completado"
        )
        self.assertIsNone(servicio_pendiente.confirmacion_cliente_fecha)
        self.assertIsNotNone(
            servicio_pendiente.confirmacion_especialista_fecha
        )
        self.assertIsNotNone(servicio_completado.confirmacion_cliente_fecha)
        self.assertIsNotNone(
            servicio_completado.confirmacion_especialista_fecha
        )
        informe = next(
            contrato.informe
            for contrato in servicios_chat
            if contrato.estado == "completado"
        )
        self.assertEqual(informe["servicio_id"], next(
            contrato.id
            for contrato in servicios_chat
            if contrato.estado == "completado"
        ))
        self.assertIn("negociacion", informe)
        self.assertIn("no acredita pago", informe["nota"])
        self.assertEqual(len(resenas), 8)
        self.assertEqual(
            sum(resena.calificacion for resena in resenas) / len(resenas),
            4.5,
        )
        especialista_id = cargar_demo._id_especialista_demo(
            cargar_demo.fn_consultar_cuenta_por_email(
                cargar_demo.PROFESIONAL["email"]
            )
        )
        cliente_web = create_app().test_client()
        perfil_publico = cliente_web.get(
            f"/api/especialistas/{especialista_id}/perfil"
        )
        resenas_publicas = cliente_web.get(
            f"/api/resenas?especialista_id={especialista_id}"
        )
        self.assertEqual(perfil_publico.status_code, 200)
        self.assertEqual(resenas_publicas.status_code, 200)
        resenas_perfil = resenas_publicas.get_json()
        self.assertEqual(len(resenas_perfil), 8)
        self.assertEqual(
            sum(resena["calificacion"] for resena in resenas_perfil)
            / len(resenas_perfil),
            4.5,
        )
        especialista_interactivo_id = cargar_demo._id_especialista_demo(
            cargar_demo.fn_consultar_cuenta_por_email(
                cargar_demo.PROFESIONAL_INTERACTIVO["email"]
            )
        )
        perfil_interactivo = cliente_web.get(
            f"/api/especialistas/{especialista_interactivo_id}/perfil"
        )
        self.assertEqual(perfil_interactivo.status_code, 200)

        conversaciones = self.conversaciones_demo()
        self.assertEqual(len(conversaciones), 3)
        registros = almacenamiento.cargar("mensajes")
        for conversacion in conversaciones:
            guardada = next(
                registro
                for registro in registros
                if registro.get("conversacion_id") == conversacion["id"]
            )
            if conversacion["demo_id"] == (
                cargar_demo.CONVERSACION_INTERACTIVA_DEMO["demo_id"]
            ):
                self.assertEqual(guardada.get("propuestas", []), [])
                cuenta_cliente = cargar_demo.fn_consultar_cuenta_por_email(
                    cargar_demo.CLIENTE_INTERACTIVO["email"]
                )
                self.assertTrue(any(
                    mensaje.get("remitente_id") == cuenta_cliente.id
                    and mensaje.get("tipo") == "mensaje"
                    for mensaje in registros
                    if mensaje.get("conversacion_id") == conversacion["id"]
                ))
            else:
                self.assertEqual(len(guardada["propuestas"]), 1)
                self.assertEqual(
                    guardada["propuestas"][0]["estado"],
                    "aceptada",
                )
                servicio = next(
                    contrato
                    for contrato in servicios_chat
                    if contrato.conversacion_id == conversacion["id"]
                )
                confirmaciones = [
                    mensaje
                    for mensaje in registros
                    if mensaje.get("conversacion_id") == conversacion["id"]
                    and mensaje.get("tipo_mensaje")
                    == "confirmacion_finalizacion"
                ]
                self.assertEqual(
                    len(confirmaciones),
                    1 if servicio.estado == "pendiente" else 2,
                )
        for dato in (
            cargar_demo.PROFESIONAL["email"],
            cargar_demo.CLIENTE["email"],
            cargar_demo.PROFESIONAL["profile"]["name"],
            cargar_demo.CLIENTE["profile"]["name"],
            cargar_demo.PROFESIONAL_INTERACTIVO["email"],
            cargar_demo.CLIENTE_INTERACTIVO["email"],
            cargar_demo.PROFESIONAL_INTERACTIVO["profile"]["name"],
            cargar_demo.CLIENTE_INTERACTIVO["profile"]["name"],
            *self.contrasenas_usadas,
        ):
            self.assertNotIn(dato, salida)

    def test_segunda_carga_no_duplica_servicios_propuestas_informes_ni_resenas(self):
        self.cargar()
        self.cargar()

        servicios_activos = self.servicios_activos()
        servicios_chat = [
            contrato
            for contrato in servicios_activos
            if contrato.origen == "chat"
        ]
        conversaciones = self.conversaciones_demo()
        self.assertEqual(len(servicios_activos), 10)
        self.assertEqual(len(servicios_chat), 2)
        self.assertEqual(len(self.resenas_guardadas()), 8)
        self.assertEqual(
            sum(contrato.informe is not None for contrato in servicios_chat),
            1,
        )
        registros = almacenamiento.cargar("mensajes")
        for servicio in servicios_chat:
            conversacion = next(
                conversacion
                for conversacion in conversaciones
                if conversacion["id"] == servicio.conversacion_id
            )
            confirmaciones = [
                mensaje
                for mensaje in registros
                if mensaje.get("conversacion_id") == conversacion["id"]
                and mensaje.get("tipo_mensaje") == "confirmacion_finalizacion"
            ]
            self.assertEqual(
                len(confirmaciones),
                1 if servicio.estado == "pendiente" else 2,
            )
        self.assertEqual(len(conversaciones), 3)
        for conversacion in conversaciones:
            guardada = next(
                registro
                for registro in registros
                if registro.get("conversacion_id") == conversacion["id"]
            )
            propuestas_esperadas = (
                0
                if conversacion["demo_id"]
                == cargar_demo.CONVERSACION_INTERACTIVA_DEMO["demo_id"]
                else 1
            )
            self.assertEqual(
                len(guardada.get("propuestas", [])),
                propuestas_esperadas,
            )

    def test_reinicio_solo_retira_las_conversaciones_y_servicios_demo(self):
        self.cargar()
        conversaciones_anteriores = {
            conversacion["id"] for conversacion in self.conversaciones_demo()
        }
        conversacion_interactiva = next(
            conversacion
            for conversacion in self.conversaciones_demo()
            if conversacion["demo_id"]
            == cargar_demo.CONVERSACION_INTERACTIVA_DEMO["demo_id"]
        )
        cuenta_cliente_interactivo = cargar_demo.fn_consultar_cuenta_por_email(
            cargar_demo.CLIENTE_INTERACTIVO["email"]
        )
        cuenta_profesional_interactivo = (
            cargar_demo.fn_consultar_cuenta_por_email(
                cargar_demo.PROFESIONAL_INTERACTIVO["email"]
            )
        )
        conversacion_detallada = iniciar_conversacion_demo(
            cuenta_cliente_interactivo.id,
            cargar_demo._id_especialista_demo(cuenta_profesional_interactivo),
            cargar_demo.CONVERSACION_INTERACTIVA_DEMO["demo_id"],
        )
        self.assertFalse(conversacion_detallada["es_demo"])
        propuesta = enviar_propuesta(
            cuenta_profesional_interactivo.id,
            conversacion_interactiva["id"],
            {
                campo: cargar_demo.SERVICIOS_CHAT_DEMO[0][campo]
                for campo in (
                    "servicio",
                    "alcance",
                    "precio",
                    "fecha",
                    "lugar",
                    "condiciones",
                )
            },
        )["propuesta_actual"]
        propuesta_interactiva_id = propuesta["id"]
        self.assertEqual(conversacion_detallada["id"], conversacion_interactiva["id"])
        aceptar_propuesta(
            cuenta_cliente_interactivo.id,
            conversacion_interactiva["id"],
            propuesta_interactiva_id,
        )
        unrelated = fn_crear_contrato(
            "Cliente ajeno",
            "Especialista ajeno",
            "Servicio ajeno",
            50000,
        )
        cuenta_ajena = fn_crear_cuenta(
            "cuenta.ajena.demo@example.com",
            secrets.token_urlsafe(20),
            {
                "accountType": "client",
                "name": "Cuenta ajena de prueba",
                "city": "Popayán, Cauca",
            },
        )
        registros = almacenamiento.cargar("mensajes")
        registros.extend([
            {
                "tipo": "conversacion",
                "conversacion_id": "chat-ajeno",
                "participantes": [901, 902],
            },
            {
                "tipo": "mensaje",
                "id": "mensaje-ajeno",
                "conversacion_id": "chat-ajeno",
                "texto": "Conversación ajena que debe conservarse.",
            },
        ])
        almacenamiento.guardar("mensajes", registros)

        salida = self.cargar(reiniciar=True)

        contratos = fn_historial_contratos()
        servicios_chat_anteriores = [
            contrato
            for contrato in contratos
            if contrato.origen == "chat"
            and contrato.conversacion_id in conversaciones_anteriores
        ]
        self.assertEqual(len(servicios_chat_anteriores), 3)
        self.assertTrue(all(
            contrato.estado == "eliminado" and contrato.informe is None
            for contrato in servicios_chat_anteriores
        ))
        self.assertEqual(
            next(contrato for contrato in contratos if contrato.id == unrelated.id).estado,
            unrelated.estado,
        )
        self.assertEqual(len(self.servicios_activos()), 11)
        self.assertEqual(len(self.resenas_guardadas()), 8)
        self.assertEqual(len(self.cuentas_guardadas()), 5)
        conversaciones_nuevas = {
            conversacion["id"] for conversacion in self.conversaciones_demo()
        }
        self.assertEqual(len(conversaciones_nuevas), 3)
        self.assertTrue(conversaciones_nuevas.isdisjoint(conversaciones_anteriores))
        registros_nuevos = almacenamiento.cargar("mensajes")
        self.assertFalse(any(
            propuesta_guardada.get("id") == propuesta_interactiva_id
            for registro in registros_nuevos
            if registro.get("tipo") == "conversacion"
            for propuesta_guardada in registro.get("propuestas", [])
        ))
        self.assertFalse(any(
            registro.get("conversacion_id") == conversacion_interactiva["id"]
            for registro in registros_nuevos
        ))
        cuenta_ajena_recuperada = cargar_demo.fn_consultar_cuenta_por_email(
            "cuenta.ajena.demo@example.com"
        )
        self.assertEqual(cuenta_ajena_recuperada.id, cuenta_ajena.id)
        self.assertTrue(any(
            registro.get("conversacion_id") == "chat-ajeno"
            for registro in registros_nuevos
        ))
        self.assertTrue(any(
            registro.get("id") == "mensaje-ajeno"
            for registro in registros_nuevos
        ))
        for dato in (
            cargar_demo.PROFESIONAL["email"],
            cargar_demo.CLIENTE["email"],
            cargar_demo.PROFESIONAL["profile"]["name"],
            cargar_demo.CLIENTE["profile"]["name"],
            cargar_demo.PROFESIONAL_INTERACTIVO["email"],
            cargar_demo.CLIENTE_INTERACTIVO["email"],
            cargar_demo.PROFESIONAL_INTERACTIVO["profile"]["name"],
            cargar_demo.CLIENTE_INTERACTIVO["profile"]["name"],
            *self.contrasenas_usadas,
        ):
            self.assertNotIn(dato, salida)

    def test_informe_requiere_la_propuesta_aceptada_del_servicio(self):
        contrato = SimpleNamespace(
            id=501,
            origen="chat",
            propuesta_id="propuesta-aceptada",
        )

        with self.assertRaises(ConflictoEstadoError):
            fn_generar_informe_chat(contrato, [])

    def test_login_permisos_informe_y_persistencia_tras_recrear_app(self):
        self.cargar()
        aplicacion = create_app()
        cliente = aplicacion.test_client()
        especialista = aplicacion.test_client()
        credenciales = (
            (
                cliente,
                cargar_demo.CLIENTE["email"],
                self.contrasenas_por_tipo["cliente"],
                "client",
            ),
            (
                especialista,
                cargar_demo.PROFESIONAL["email"],
                self.contrasenas_por_tipo["especialista"],
                "specialist",
            ),
        )
        for sesion, correo, contrasena, tipo in credenciales:
            respuesta = sesion.post(
                "/api/sessions",
                json={"email": correo, "password": contrasena},
            )
            self.assertEqual(respuesta.status_code, 200)
            self.assertEqual(respuesta.get_json()["accountType"], tipo)

        for datos, tipo in (
            (cargar_demo.CLIENTE_INTERACTIVO, "client"),
            (cargar_demo.PROFESIONAL_INTERACTIVO, "specialist"),
        ):
            sesion_demo = aplicacion.test_client()
            respuesta = sesion_demo.post(
                "/api/sessions",
                json={
                    "email": datos["email"],
                    "password": self.contrasenas_por_tipo[
                        "cliente interactivo"
                        if tipo == "client"
                        else "especialista interactivo"
                    ],
                },
            )
            self.assertEqual(respuesta.status_code, 200)
            self.assertEqual(respuesta.get_json()["accountType"], tipo)

        mensajes_cliente = cliente.get("/api/mensajes")
        mensajes_especialista = especialista.get("/api/mensajes")
        self.assertEqual(mensajes_cliente.status_code, 200)
        self.assertEqual(mensajes_especialista.status_code, 200)
        self.assertEqual(len(mensajes_cliente.get_json()), 2)
        self.assertEqual(len(mensajes_especialista.get_json()), 2)

        servicios = especialista.get("/api/me/contratos").get_json()
        servicio_pendiente = next(
            servicio
            for servicio in servicios
            if servicio["origen"] == "chat"
            and servicio["estado"] == "pendiente"
        )
        servicio_completado = next(
            servicio
            for servicio in servicios
            if servicio["origen"] == "chat"
            and servicio["estado"] == "completado"
        )
        self.assertIsNone(
            servicio_pendiente["confirmacion_cliente_fecha"]
        )
        self.assertIsNotNone(
            servicio_pendiente["confirmacion_especialista_fecha"]
        )
        recibo_pendiente = cliente.get(
            f"/api/me/contratos/{servicio_pendiente['id']}/recibo"
        )
        self.assertEqual(recibo_pendiente.status_code, 409)
        no_usa_patch = cliente.patch(
            f"/api/me/contratos/{servicio_pendiente['id']}",
            json={"estado": "completado"},
        )
        self.assertEqual(no_usa_patch.status_code, 409)
        especialista_repite = especialista.post(
            "/api/me/contratos/"
            f"{servicio_pendiente['id']}/confirmar-finalizacion",
        )
        self.assertEqual(especialista_repite.status_code, 409)
        confirmacion_cliente = cliente.post(
            "/api/me/contratos/"
            f"{servicio_pendiente['id']}/confirmar-finalizacion",
        )
        self.assertEqual(confirmacion_cliente.status_code, 200)
        self.assertEqual(confirmacion_cliente.get_json()["estado"], "completado")
        self.assertIsInstance(confirmacion_cliente.get_json()["informe"], dict)
        cliente_repite = cliente.post(
            "/api/me/contratos/"
            f"{servicio_pendiente['id']}/confirmar-finalizacion",
        )
        self.assertEqual(cliente_repite.status_code, 409)

        for sesion, servicio in (
            (cliente, servicio_completado),
            (especialista, servicio_completado),
            (cliente, servicio_pendiente),
            (especialista, servicio_pendiente),
        ):
            informe = sesion.get(
                f"/api/me/contratos/{servicio['id']}/informe"
            )
            self.assertEqual(informe.status_code, 200)
            self.assertIn("text/html", informe.content_type)
            self.assertIn(b"no acredita pago", informe.data)
            recibo = sesion.get(
                f"/api/me/contratos/{servicio['id']}/recibo"
            )
            self.assertEqual(recibo.status_code, 200)
            self.assertIn("application/pdf", recibo.content_type)
            self.assertTrue(recibo.data.startswith(b"%PDF"))

        tercero = fn_crear_cuenta(
            "tercero.prueba@example.com",
            secrets.token_urlsafe(20),
            {
                "accountType": "client",
                "name": "Cuenta ajena de prueba",
                "city": "Popayán, Cauca",
            },
        )
        sesion_tercero = aplicacion.test_client()
        with sesion_tercero.session_transaction() as sesion:
            sesion["cuenta_id"] = tercero.id
        denegado = sesion_tercero.get(
            f"/api/me/contratos/{servicio_completado['id']}/informe"
        )
        self.assertEqual(denegado.status_code, 403)
        recibo_denegado = sesion_tercero.get(
            f"/api/me/contratos/{servicio_completado['id']}/recibo"
        )
        self.assertEqual(recibo_denegado.status_code, 403)

        app_reiniciada = create_app().test_client()
        login_cliente = app_reiniciada.post(
            "/api/sessions",
            json={
                "email": cargar_demo.CLIENTE["email"],
                "password": self.contrasenas_por_tipo["cliente"],
            },
        )
        self.assertEqual(login_cliente.status_code, 200)
        persistidos = app_reiniciada.get("/api/me/contratos").get_json()
        servicio_persistido = next(
            servicio
            for servicio in persistidos
            if servicio["id"] == servicio_pendiente["id"]
        )
        self.assertEqual(servicio_persistido["estado"], "completado")
        self.assertIsInstance(servicio_persistido["informe"], dict)
        informe_persistido = app_reiniciada.get(
            f"/api/me/contratos/{servicio_pendiente['id']}/informe"
        )
        self.assertEqual(informe_persistido.status_code, 200)
        recibo_persistido = app_reiniciada.get(
            f"/api/me/contratos/{servicio_pendiente['id']}/recibo"
        )
        self.assertEqual(recibo_persistido.status_code, 200)
        self.assertTrue(recibo_persistido.data.startswith(b"%PDF"))
        self.assertEqual(len(app_reiniciada.get("/api/mensajes").get_json()), 2)


if __name__ == "__main__":
    unittest.main()
