import contextlib
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import almacenamiento
import cargar_demo
from api import create_app
from contratos import fn_crear_contrato
from cuentas.cuenta_gestion import fn_crear_cuenta
from mensajes import consultar_conversaciones_demo


class CargarDemoTests(unittest.TestCase):
    def setUp(self):
        self.directorio_temporal = tempfile.TemporaryDirectory()
        raiz_temporal = Path(self.directorio_temporal.name)
        self.data_dir = raiz_temporal / "data"
        self.fotos = raiz_temporal / "profile-photos"
        self.profile_images = Path(cargar_demo.PROFILE_IMAGES_DIR)
        self.fotos.mkdir()
        self.data_patcher = patch(
            "almacenamiento.DATA_DIR",
            self.data_dir,
        )
        self.fotos_patcher = patch("cargar_demo.PROFILE_PHOTOS_DIR", self.fotos)
        self.profile_images_patcher = patch(
            "cargar_demo.PROFILE_IMAGES_DIR",
            self.profile_images,
        )
        self.data_patcher.start()
        self.fotos_patcher.start()
        self.profile_images_patcher.start()
        self.addCleanup(self.data_patcher.stop)
        self.addCleanup(self.fotos_patcher.stop)
        self.addCleanup(self.profile_images_patcher.stop)
        self.addCleanup(self.directorio_temporal.cleanup)
        self.contrasenas_por_email = {}
        self.credenciales_recibidas = {}
        self.indice_contrasena = 0
        self.numero_carga = 0
        self.numero_foto = 0
        self.foto_patcher = patch(
            "cargar_demo._guardar_foto_perfil",
            side_effect=self.guardar_foto_temporal,
        )
        self.foto_patcher.start()
        self.addCleanup(self.foto_patcher.stop)

    def guardar_foto_temporal(self, archivo):
        self.numero_foto += 1
        nombre = f"avatar-demo-{self.numero_foto}.png"
        (self.fotos / nombre).write_bytes(archivo.stream.read())
        return f"/profile-photos/{nombre}", nombre

    def nueva_contrasena_prueba(self):
        indice = self.indice_contrasena
        self.indice_contrasena += 1
        correo = cargar_demo.CUENTAS_DEMO[indice][1]["email"]
        contrasena = (
            f"clave-prueba-demo-{self.numero_carga}-{indice:02d}-larga"
        )
        self.contrasenas_por_email[correo] = contrasena
        return contrasena

    def cargar(self, reiniciar=False):
        self.indice_contrasena = 0
        self.numero_carga += 1
        salida = StringIO()
        with (
            patch(
                "cargar_demo._nueva_contrasena_demo",
                side_effect=self.nueva_contrasena_prueba,
            ),
            contextlib.redirect_stdout(salida),
        ):
            self.credenciales_recibidas = cargar_demo.cargar_demo(
                reiniciar=reiniciar
            )
        return salida.getvalue()

    def cuentas_guardadas(self):
        return almacenamiento.cargar("cuentas")

    def contratos_guardados(self):
        return cargar_demo._historial_contratos_sin_migrar()

    def servicios_chat_activos(self):
        return [
            contrato
            for contrato in self.contratos_guardados()
            if contrato.origen == "chat" and contrato.estado != "eliminado"
        ]

    def conversaciones_demo(self):
        return consultar_conversaciones_demo(
            cargar_demo.IDS_CONVERSACIONES_DEMO
        )

    def test_crea_perfiles_contactables_y_tres_estados_de_servicio(self):
        salida = self.cargar()

        cuentas = self.cuentas_guardadas()
        self.assertEqual(len(cuentas), 13)
        self.assertEqual(len(self.credenciales_recibidas), 13)
        self.assertEqual(
            {cuenta["email"] for cuenta in cuentas},
            {datos["email"] for _, datos, _ in cargar_demo.CUENTAS_DEMO},
        )
        self.assertTrue(all(
            cuenta["email"].endswith("@demo.worknet.local")
            for cuenta in cuentas
        ))
        self.assertEqual(
            sum(cuenta["profile"]["accountType"] == "client" for cuenta in cuentas),
            7,
        )
        self.assertEqual(
            sum(
                cuenta["profile"]["accountType"] == "specialist"
                for cuenta in cuentas
            ),
            6,
        )

        app = create_app()
        app.config["TESTING"] = True
        cliente = app.test_client()
        listado = cliente.get("/api/especialistas")
        self.assertEqual(listado.status_code, 200)
        especialistas = listado.get_json()
        self.assertEqual(len(especialistas), 6)
        for especialista in especialistas:
            self.assertTrue(especialista["puede_recibir_mensajes"])
            self.assertTrue(especialista["nombre"])
            self.assertTrue(especialista["profesion"])
            self.assertTrue(especialista["descripcion"])
            self.assertGreater(especialista["tarifa"], 0)
            self.assertTrue(especialista["ciudad"])
            self.assertTrue(especialista["foto"].startswith("/img/perfiles/"))
            self.assertTrue(cargar_demo._foto_perfil_existe(especialista["foto"]))
            perfil = cliente.get(
                f"/api/especialistas/{especialista['id']}/perfil"
            )
            self.assertEqual(perfil.status_code, 200)
            self.assertEqual(perfil.get_json()["tarifa"], especialista["tarifa"])

        servicios = self.servicios_chat_activos()
        self.assertEqual(len(servicios), 3)
        for datos in cargar_demo.SERVICIOS_CHAT_DEMO:
            servicio = next(
                servicio
                for servicio in servicios
                if servicio.conversacion_id
                == next(
                    conversacion["id"]
                    for conversacion in self.conversaciones_demo()
                    if conversacion["demo_id"] == datos["demo_id"]
                )
            )
            total_confirmaciones = sum((
                bool(servicio.confirmacion_cliente_fecha),
                bool(servicio.confirmacion_especialista_fecha),
            ))
            self.assertEqual(total_confirmaciones, datos["confirmaciones"])
            self.assertEqual(servicio.estado, datos["estado"])
            self.assertEqual(servicio.origen, "chat")

        completado = next(
            servicio for servicio in servicios if servicio.estado == "completado"
        )
        self.assertIsInstance(completado.informe, dict)
        self.assertEqual(completado.informe["servicio_id"], completado.id)
        resenas = [
            resena
            for resena in almacenamiento.cargar("resenas")
            if resena["contrato_id"] == completado.id
        ]
        self.assertEqual(len(resenas), 1)
        self.assertEqual(resenas[0]["calificacion"], 5)
        self.assertEqual(len(self.conversaciones_demo()), 5)
        conversaciones_guardadas = [
            registro
            for registro in almacenamiento.cargar("mensajes")
            if registro.get("tipo") == "conversacion"
        ]
        for datos in cargar_demo.SERVICIOS_CHAT_DEMO:
            conversacion = next(
                registro
                for registro in conversaciones_guardadas
                if registro.get("demo_id") == datos["demo_id"]
            )
            self.assertEqual(
                [propuesta["tipo"] for propuesta in conversacion["propuestas"]],
                ["propuesta", "contraoferta"],
            )
            self.assertEqual(
                [propuesta["estado"] for propuesta in conversacion["propuestas"]],
                ["reemplazada", "aceptada"],
            )
            self.assertTrue(
                cargar_demo._foto_perfil_existe(conversacion["foto"])
            )
            self.assertTrue(
                cargar_demo._foto_perfil_existe(conversacion["cliente_foto"])
            )

        for _, datos, _ in cargar_demo.CUENTAS_DEMO:
            login_cliente = app.test_client()
            respuesta = login_cliente.post(
                "/api/sessions",
                json={
                    "email": datos["email"],
                    "password": self.contrasenas_por_email[datos["email"]],
                },
            )
            self.assertEqual(respuesta.status_code, 200, datos["email"])
            self.assertTrue(
                cargar_demo._foto_perfil_existe(
                    datos["profile"]["photoUrl"]
                )
            )

        credenciales = self.contrasenas_por_email[
            cargar_demo.CLIENTE["email"]
        ]
        login = cliente.post(
            "/api/sessions",
            json={
                "email": cargar_demo.CLIENTE["email"],
                "password": credenciales,
            },
        )
        self.assertEqual(login.status_code, 200)
        contratos_cliente = cliente.get("/api/me/contratos").get_json()
        contrato_visible = next(
            contrato
            for contrato in contratos_cliente
            if contrato["id"] == completado.id
        )
        self.assertEqual(contrato_visible["estado"], "completado")
        self.assertEqual(
            contrato_visible["especialista_foto"],
            cargar_demo.PROFESIONAL_SECUNDARIO["profile"]["photoUrl"],
        )
        self.assertEqual(
            contrato_visible["cliente_foto"],
            cargar_demo.CLIENTE["profile"]["photoUrl"],
        )
        recibo = cliente.get(
            f"/api/me/contratos/{completado.id}/recibo"
        )
        self.assertEqual(recibo.status_code, 200)
        self.assertEqual(recibo.mimetype, "application/pdf")
        self.assertTrue(recibo.data.startswith(b"%PDF"))
        perfil_id = next(
            especialista["id"]
            for especialista in especialistas
            if especialista["nombre"]
            == cargar_demo.PROFESIONAL_SECUNDARIO["profile"]["name"]
        )
        resenas_publicas = cliente.get(
            f"/api/resenas?especialista_id={perfil_id}"
        )
        self.assertEqual(resenas_publicas.status_code, 200)
        self.assertEqual(len(resenas_publicas.get_json()), 1)

        for _, datos, _ in cargar_demo.CUENTAS_DEMO:
            self.assertNotIn(datos["email"], salida)
            self.assertNotIn(datos["profile"]["name"], salida)
            self.assertNotIn(
                self.contrasenas_por_email[datos["email"]].encode(),
                (self.data_dir / "cuentas.json").read_bytes(),
            )
        for contrasena in self.contrasenas_por_email.values():
            self.assertNotIn(contrasena, salida)

    def test_segunda_carga_no_duplica_cuentas_servicios_resenas_ni_chats(self):
        self.cargar()
        self.assertEqual(len(self.credenciales_recibidas), 13)
        hashes_antes = {
            cuenta["email"]: cuenta["password_hash"]
            for cuenta in self.cuentas_guardadas()
        }
        conversaciones_antes = {
            conversacion["id"] for conversacion in self.conversaciones_demo()
        }

        self.cargar()

        self.assertEqual(self.credenciales_recibidas, {})
        self.assertEqual(
            {
                cuenta["email"]: cuenta["password_hash"]
                for cuenta in self.cuentas_guardadas()
            },
            hashes_antes,
        )
        self.assertEqual(len(self.servicios_chat_activos()), 3)
        self.assertEqual(len(almacenamiento.cargar("resenas")), 1)
        self.assertEqual(len(self.conversaciones_demo()), 5)
        self.assertEqual(
            {conversacion["id"] for conversacion in self.conversaciones_demo()},
            conversaciones_antes,
        )
        self.assertEqual(
            sum(
                len(conversacion.get("propuestas", []))
                for conversacion in almacenamiento.cargar("mensajes")
                if conversacion.get("tipo") == "conversacion"
                and conversacion.get("demo_id")
                in {servicio["demo_id"] for servicio in cargar_demo.SERVICIOS_CHAT_DEMO}
            ),
            6,
        )

    def test_reinicio_solo_elimina_los_datos_de_sus_correos_demo(self):
        self.cargar()
        contrasenas_anteriores = dict(self.contrasenas_por_email)
        conversaciones_anteriores = {
            conversacion["id"] for conversacion in self.conversaciones_demo()
        }
        servicio_demo_eliminado = self.servicios_chat_activos()[0]
        cargar_demo.fn_eliminar_servicio_demo_chat(
            servicio_demo_eliminado.id,
            servicio_demo_eliminado.conversacion_id,
        )
        unrelated = fn_crear_cuenta(
            "ajeno@demo.worknet.local",
            "contrasena-ajena-de-prueba-larga",
            {
                "accountType": "client",
                "name": "Cuenta externa",
                "city": "Popayán",
            },
        )
        servicio_ajeno = fn_crear_contrato(
            "Cuenta externa",
            "Especialista externo",
            "Servicio externo",
            50000,
            p_cliente_id=unrelated.id,
        )
        mensajes = almacenamiento.cargar("mensajes")
        mensajes.extend([
            {
                "tipo": "conversacion",
                "conversacion_id": "chat-ajeno",
                "participantes": [unrelated.id],
                "demo_id": "worknet-otro-demo",
            },
            {
                "tipo": "mensaje",
                "id": "mensaje-ajeno",
                "conversacion_id": "chat-ajeno",
                "texto": "Conversación ajena que se conserva.",
            },
        ])
        almacenamiento.guardar("mensajes", mensajes)

        salida = self.cargar(reiniciar=True)

        self.assertEqual(len(self.cuentas_guardadas()), 14)
        self.assertEqual(len(self.credenciales_recibidas), 13)
        ids_cuentas_demo = {
            cuenta["id"]
            for cuenta in self.cuentas_guardadas()
            if cuenta["email"].endswith("@demo.worknet.local")
            and cuenta["email"]
            != "ajeno@demo.worknet.local"
        }
        servicios_demo = [
            servicio
            for servicio in self.contratos_guardados()
            if servicio.origen == "chat"
            and servicio.cliente_id in ids_cuentas_demo
            and servicio.servicio
            in {datos["servicio"] for datos in cargar_demo.SERVICIOS_CHAT_DEMO}
        ]
        self.assertEqual(len(servicios_demo), 3)
        self.assertCountEqual(
            [servicio.estado for servicio in servicios_demo],
            [datos["estado"] for datos in cargar_demo.SERVICIOS_CHAT_DEMO],
        )
        for correo, contrasena in contrasenas_anteriores.items():
            self.assertNotEqual(
                self.contrasenas_por_email[correo],
                contrasena,
            )
        for _, datos, _ in cargar_demo.CUENTAS_DEMO:
            login_cliente = create_app().test_client()
            respuesta = login_cliente.post(
                "/api/sessions",
                json={
                    "email": datos["email"],
                    "password": self.contrasenas_por_email[datos["email"]],
                },
            )
            self.assertEqual(respuesta.status_code, 200, datos["email"])
        self.assertIsNotNone(
            cargar_demo.fn_consultar_cuenta_por_email(
                "ajeno@demo.worknet.local"
            )
        )
        contratos = self.contratos_guardados()
        self.assertEqual(
            next(
                contrato
                for contrato in contratos
                if contrato.id == servicio_ajeno.id
            ).estado,
            servicio_ajeno.estado,
        )
        self.assertEqual(len(self.servicios_chat_activos()), 3)
        conversaciones_nuevas = {
            conversacion["id"] for conversacion in self.conversaciones_demo()
        }
        self.assertEqual(len(conversaciones_nuevas), 5)
        self.assertTrue(conversaciones_nuevas.isdisjoint(conversaciones_anteriores))
        mensajes_nuevos = almacenamiento.cargar("mensajes")
        self.assertTrue(any(
            registro.get("conversacion_id") == "chat-ajeno"
            for registro in mensajes_nuevos
        ))
        self.assertTrue(any(
            registro.get("id") == "mensaje-ajeno"
            for registro in mensajes_nuevos
        ))
        self.assertNotIn("ajeno@demo.worknet.local", salida)
        for _, datos, _ in cargar_demo.CUENTAS_DEMO:
            self.assertNotIn(datos["email"], salida)
            self.assertNotIn(datos["profile"]["name"], salida)
        for contrasena in self.contrasenas_por_email.values():
            self.assertNotIn(contrasena, salida)

    def test_reinicio_rechaza_conversacion_demo_vinculada_a_otra_cuenta(self):
        self.cargar()
        unrelated = fn_crear_cuenta(
            "externa@demo.worknet.local",
            "contrasena-externa-de-prueba-larga",
            {
                "accountType": "client",
                "name": "Cuenta externa",
                "city": "Cali",
            },
        )
        mensajes = almacenamiento.cargar("mensajes")
        mensajes.append({
            "tipo": "conversacion",
            "conversacion_id": "chat-ajeno-con-etiqueta-reservada",
            "participantes": [unrelated.id],
            "demo_id": cargar_demo.SERVICIOS_CHAT_DEMO[0]["demo_id"],
        })
        almacenamiento.guardar("mensajes", mensajes)
        cuentas_antes = (self.data_dir / "cuentas.json").read_bytes()
        contratos_antes = (self.data_dir / "contratos.json").read_bytes()

        with self.assertRaisesRegex(ValueError, "cuentas ajenas"):
            self.cargar(reiniciar=True)

        self.assertEqual(
            (self.data_dir / "cuentas.json").read_bytes(),
            cuentas_antes,
        )
        self.assertEqual(
            (self.data_dir / "contratos.json").read_bytes(),
            contratos_antes,
        )


if __name__ == "__main__":
    unittest.main()
