import unittest
from types import SimpleNamespace
from unittest.mock import patch

from api import create_app


class ApiMensajesTests(unittest.TestCase):
    def setUp(self):
        self.registros = []
        self.cargar_patch = patch(
            "mensajes.almacenamiento.cargar",
            side_effect=lambda nombre: self.registros,
        )
        self.guardar_patch = patch(
            "mensajes.almacenamiento.guardar",
            side_effect=self.guardar,
        )
        self.cargar_patch.start()
        self.guardar_patch.start()
        self.addCleanup(self.cargar_patch.stop)
        self.addCleanup(self.guardar_patch.stop)

        app = create_app()
        app.config["TESTING"] = True
        self.cliente = app.test_client()
        with self.cliente.session_transaction() as sesion:
            sesion["cuenta_id"] = 17

    def guardar(self, nombre, registros):
        self.assertEqual(nombre, "mensajes")
        self.registros[:] = registros

    def nueva_conversacion(self):
        with (
            patch(
                "mensajes.buscar_especialista",
                return_value={
                    "id": 41,
                    "nombre": "Ana Martínez",
                    "profesion": "Electricista",
                    "ciudad": "Cali, Valle del Cauca",
                    "foto": "/profile-photos/ana.png",
                    "_cuenta_id": 18,
                },
            ),
            patch(
                "mensajes.fn_obtener_perfil",
                return_value={
                    "name": "Luis Pérez",
                    "city": "Popayán, Cauca",
                    "photoUrl": "/profile-photos/luis.png",
                },
            ),
        ):
            respuesta = self.cliente.post(
                "/api/mensajes/iniciar",
                json={"especialista_id": 41},
            )
        self.assertEqual(respuesta.status_code, 201)
        return respuesta.get_json()

    def test_usuario_sin_sesion_no_puede_consultar_mensajes(self):
        respuesta = self.cliente.application.test_client().get("/api/mensajes")

        self.assertEqual(respuesta.status_code, 401)

    def test_perfil_de_demo_permite_enviar_mensajes_sin_receptor_real(self):
        with (
            patch(
                "mensajes.buscar_especialista",
                return_value={
                    "id": 41,
                    "nombre": "Ana Martínez",
                    "profesion": "Electricista",
                    "ciudad": "Cali, Valle del Cauca",
                },
            ),
            patch(
                "mensajes.fn_obtener_perfil",
                return_value={"name": "Luis Pérez", "city": "Popayán"},
            ),
        ):
            respuesta = self.cliente.post(
                "/api/mensajes/iniciar",
                json={"especialista_id": 41},
            )

        self.assertEqual(respuesta.status_code, 201)
        conversacion = respuesta.get_json()
        self.assertTrue(conversacion["es_demo"])
        self.assertFalse(conversacion["puede_proponer_precio"])
        self.assertEqual(self.registros[0]["participantes"], [17])

        enviado = self.cliente.post(
            "/api/mensajes",
            json={
                "conversacion_id": conversacion["id"],
                "texto": "Hola, quisiera consultar por el servicio.",
            },
        )

        self.assertEqual(enviado.status_code, 201)
        guardadas = self.cliente.get("/api/mensajes").get_json()
        self.assertEqual(len(guardadas), 1)
        self.assertTrue(guardadas[0]["es_demo"])
        self.assertEqual(
            guardadas[0]["mensajes"][0]["texto"],
            "Hola, quisiera consultar por el servicio.",
        )

    def test_chat_compartido_persiste_mensajes_entre_cuentas(self):
        conversacion = self.nueva_conversacion()
        creado = self.cliente.post(
            "/api/mensajes",
            json={
                "conversacion_id": conversacion["id"],
                "texto": "¿Cuánto cuesta instalar el servicio?",
            },
        )
        self.assertEqual(creado.status_code, 201)

        otro_cliente = self.cliente.application.test_client()
        with otro_cliente.session_transaction() as sesion:
            sesion["cuenta_id"] = 18
        self.registros[0].pop("cliente_foto")
        with patch(
            "mensajes.fn_obtener_perfil",
            return_value={"photoUrl": "/profile-photos/luis-actualizada.png"},
        ):
            recibidos = otro_cliente.get("/api/mensajes").get_json()

        self.assertEqual(len(recibidos), 1)
        self.assertEqual(recibidos[0]["nombre"], "Luis Pérez")
        self.assertEqual(
            recibidos[0]["foto"],
            "/profile-photos/luis-actualizada.png",
        )
        self.assertEqual(recibidos[0]["mensajes"][0]["de"], "otro")
        self.assertEqual(
            recibidos[0]["mensajes"][0]["texto"],
            "¿Cuánto cuesta instalar el servicio?",
        )

        respuesta = otro_cliente.post(
            "/api/mensajes",
            json={
                "conversacion_id": conversacion["id"],
                "texto": "El servicio cuesta 80000 pesos.",
            },
        )
        self.assertEqual(respuesta.status_code, 201)
        enviados = self.cliente.get("/api/mensajes").get_json()
        self.assertEqual(enviados[0]["mensajes"][-1]["de"], "otro")

    def test_contratar_requiere_que_el_especialista_acepte_el_precio(self):
        conversacion = self.nueva_conversacion()
        precio_minimo_invalido = self.cliente.post(
            f"/api/mensajes/{conversacion['id']}/precio",
            json={"accion": "proponer", "precio": 0.001},
        )
        propuesta = self.cliente.post(
            f"/api/mensajes/{conversacion['id']}/precio",
            json={"accion": "proponer", "precio": 80000},
        )
        self.assertEqual(precio_minimo_invalido.status_code, 400)
        self.assertEqual(propuesta.status_code, 200)
        self.assertIsNone(propuesta.get_json()["precio_acordado"])
        self.assertFalse(propuesta.get_json()["puede_aceptar_precio"])

        otro_cliente = self.cliente.application.test_client()
        with otro_cliente.session_transaction() as sesion:
            sesion["cuenta_id"] = 18
        pendiente = otro_cliente.get("/api/mensajes").get_json()[0]
        self.assertTrue(pendiente["puede_aceptar_precio"])
        aceptado = otro_cliente.post(
            f"/api/mensajes/{conversacion['id']}/precio",
            json={"accion": "aceptar"},
        )
        self.assertEqual(aceptado.status_code, 200)
        self.assertEqual(aceptado.get_json()["precio_acordado"], 80000)

        cliente_actualizado = self.cliente.get("/api/mensajes").get_json()[0]
        self.assertEqual(cliente_actualizado["precio_acordado"], 80000)

        datos_contrato = {
            "especialista_id": 41,
            "conversacion_id": conversacion["id"],
            "servicio": "Instalación eléctrica",
            "precio": 79000,
        }
        with (
            patch(
                "contratos.contrato_rutas.fn_obtener_perfil",
                return_value={"name": "Luis Pérez"},
            ),
            patch(
                "contratos.contrato_rutas.listar_especialistas",
                return_value=[{
                    "id": 41,
                    "nombre": "Ana Martínez",
                    "profesion": "Electricista",
                    "ciudad": "Cali, Valle del Cauca",
                }],
            ),
            patch("contratos.contrato_rutas.fn_crear_contrato") as crear_contrato,
        ):
            precio_distinto = self.cliente.post(
                "/api/me/contratos",
                json=datos_contrato,
            )
            datos_contrato["precio"] = 80000
            crear_contrato.return_value = SimpleNamespace(
                id=501,
                a_diccionario=lambda: {"id": 501},
            )
            creado = self.cliente.post("/api/me/contratos", json=datos_contrato)
            duplicado = self.cliente.post("/api/me/contratos", json=datos_contrato)

        self.assertEqual(precio_distinto.status_code, 400)
        self.assertEqual(creado.status_code, 201)
        self.assertEqual(creado.get_json()["id"], 501)
        crear_contrato.assert_called_once()
        self.assertEqual(crear_contrato.call_args.args[4], "")
        self.assertEqual(duplicado.status_code, 400)

    def test_no_permite_eliminar_mensaje_de_otra_cuenta(self):
        conversacion = self.nueva_conversacion()
        creado = self.cliente.post(
            "/api/mensajes",
            json={
                "conversacion_id": conversacion["id"],
                "texto": "Mensaje del cliente.",
            },
        )
        mensaje_id = creado.get_json()["id"]
        otro_cliente = self.cliente.application.test_client()
        with otro_cliente.session_transaction() as sesion:
            sesion["cuenta_id"] = 18

        respuesta = otro_cliente.delete(f"/api/mensajes/{mensaje_id}")

        self.assertEqual(respuesta.status_code, 403)


if __name__ == "__main__":
    unittest.main()
