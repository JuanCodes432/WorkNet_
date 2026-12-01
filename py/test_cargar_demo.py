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
from mensajes import consultar_conversaciones_demo
from resenas import fn_consultar_resenas_especialista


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

    def nueva_contrasena_prueba(self, _tipo):
        contrasena = secrets.token_urlsafe(20)
        self.contrasenas_usadas.append(contrasena)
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
            [servicio["demo_id"] for servicio in cargar_demo.SERVICIOS_CHAT_DEMO]
        )

    def test_crea_servicios_chat_y_conserva_ocho_resenas_con_promedio_45(self):
        salida = self.cargar()

        servicios_chat = [
            contrato
            for contrato in self.servicios_activos()
            if contrato.origen == "chat"
        ]
        resenas = self.resenas_guardadas()
        self.assertEqual(len(self.cuentas_guardadas()), 2)
        self.assertEqual(len(servicios_chat), 2)
        self.assertCountEqual(
            [contrato.estado for contrato in servicios_chat],
            ["pendiente", "completado"],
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

        conversaciones = self.conversaciones_demo()
        self.assertEqual(len(conversaciones), 2)
        registros = almacenamiento.cargar("mensajes")
        for conversacion in conversaciones:
            guardada = next(
                registro
                for registro in registros
                if registro.get("conversacion_id") == conversacion["id"]
            )
            self.assertEqual(len(guardada["propuestas"]), 1)
            self.assertEqual(guardada["propuestas"][0]["estado"], "aceptada")
        for dato in (
            cargar_demo.PROFESIONAL["email"],
            cargar_demo.CLIENTE["email"],
            cargar_demo.PROFESIONAL["profile"]["name"],
            cargar_demo.CLIENTE["profile"]["name"],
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
        self.assertEqual(len(conversaciones), 2)
        registros = almacenamiento.cargar("mensajes")
        for conversacion in conversaciones:
            guardada = next(
                registro
                for registro in registros
                if registro.get("conversacion_id") == conversacion["id"]
            )
            self.assertEqual(len(guardada["propuestas"]), 1)

    def test_reinicio_solo_retira_las_conversaciones_y_servicios_demo(self):
        self.cargar()
        conversaciones_anteriores = {
            conversacion["id"] for conversacion in self.conversaciones_demo()
        }
        unrelated = fn_crear_contrato(
            "Cliente ajeno",
            "Especialista ajeno",
            "Servicio ajeno",
            50000,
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
        self.assertEqual(len(servicios_chat_anteriores), 2)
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
        self.assertEqual(len(self.cuentas_guardadas()), 2)
        conversaciones_nuevas = {
            conversacion["id"] for conversacion in self.conversaciones_demo()
        }
        self.assertEqual(len(conversaciones_nuevas), 2)
        self.assertTrue(conversaciones_nuevas.isdisjoint(conversaciones_anteriores))
        registros_nuevos = almacenamiento.cargar("mensajes")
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


if __name__ == "__main__":
    unittest.main()
