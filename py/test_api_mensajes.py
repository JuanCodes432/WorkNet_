import unittest
from unittest.mock import patch

from api import create_app


class ApiMensajesTests(unittest.TestCase):
    def setUp(self):
        self.registros = []
        self.especialistas = [
            {
                "id": 1,
                "nombre": "Carlos Gómez",
                "profesion": "Plomero",
                "ciudad": "Popayán, Cauca",
                "descripcion": "Reparación de tuberías.",
            },
            {
                "id": 41,
                "nombre": "Ana Martínez",
                "profesion": "Plomera",
                "ciudad": "Popayán, Cauca",
                "descripcion": "Reparación de tuberías.",
            }
        ]
        self.cargar_patch = patch(
            "mensajes.almacenamiento.cargar",
            side_effect=self.cargar,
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

    def cargar(self, nombre):
        if nombre == "mensajes":
            return self.registros
        if nombre == "especialistas":
            return self.especialistas
        raise AssertionError(f"Archivo inesperado: {nombre}")

    def guardar(self, nombre, registros):
        self.assertEqual(nombre, "mensajes")
        self.registros[:] = registros

    def test_consulta_inicial_crea_conversaciones_demo(self):
        respuesta = self.cliente.get("/api/mensajes")

        self.assertEqual(respuesta.status_code, 200)
        conversaciones = respuesta.get_json()
        self.assertEqual(len(conversaciones), 2)
        self.assertTrue(conversaciones[0]["mensajes"])

    def test_consulta_requiere_sesion(self):
        respuesta = self.cliente.application.test_client().get("/api/mensajes")

        self.assertEqual(respuesta.status_code, 401)

    def test_iniciar_conversacion_abre_el_chat_del_especialista(self):
        self.cliente.get("/api/mensajes")

        respuesta = self.cliente.post(
            "/api/mensajes/conversaciones",
            json={"especialista_id": 41},
        )
        repetida = self.cliente.post(
            "/api/mensajes/conversaciones",
            json={"especialista_id": 41},
        )

        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(repetida.status_code, 200)
        conversacion = respuesta.get_json()
        self.assertEqual(conversacion["nombre"], "Ana Martínez")
        self.assertEqual(conversacion["especialista_id"], 41)
        self.assertEqual(repetida.get_json()["id"], conversacion["id"])

        mensaje = self.cliente.post(
            "/api/mensajes",
            json={
                "conversacion_id": conversacion["id"],
                "texto": "¿Tienes disponibilidad para revisar una fuga?",
            },
        )
        self.assertEqual(mensaje.status_code, 201)
        actualizadas = self.cliente.get("/api/mensajes").get_json()
        chat = next(
            elemento
            for elemento in actualizadas
            if elemento["id"] == conversacion["id"]
        )
        self.assertEqual(
            chat["mensajes"][-1]["texto"],
            "¿Tienes disponibilidad para revisar una fuga?",
        )

    def test_iniciar_conversacion_reutiliza_el_chat_de_demo_existente(self):
        conversaciones = self.cliente.get("/api/mensajes").get_json()

        respuesta = self.cliente.post(
            "/api/mensajes/conversaciones",
            json={"especialista_id": 1},
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.get_json()["id"], "17:carlos")
        self.assertEqual(
            len(self.cliente.get("/api/mensajes").get_json()),
            len(conversaciones),
        )

    def test_solicitar_nueva_conversacion_crea_un_chat_vacio_del_contacto(self):
        conversaciones = self.cliente.get("/api/mensajes").get_json()
        chat_demo = next(
            elemento
            for elemento in conversaciones
            if elemento["especialista_id"] == 1
        )

        respuesta = self.cliente.post(
            "/api/mensajes/conversaciones",
            json={"especialista_id": 1, "nueva": True},
        )
        segundo_contacto = self.cliente.post(
            "/api/mensajes/conversaciones",
            json={"especialista_id": 1, "nueva": True},
        )

        self.assertEqual(respuesta.status_code, 201)
        primera = respuesta.get_json()
        segunda = segundo_contacto.get_json()
        self.assertNotEqual(primera["id"], chat_demo["id"])
        self.assertNotEqual(primera["id"], segunda["id"])
        self.assertEqual(primera["nombre"], "Carlos Gómez")
        self.assertEqual(primera["oficio"], "Plomero")
        self.assertEqual(primera["ubicacion"], "Popayán, Cauca")
        self.assertEqual(
            primera["foto"],
            "/Pagina_Principal/img/carlos-gomez.png",
        )
        self.assertEqual(primera["mensajes"], [])

    def test_iniciar_conversacion_requiere_sesion_y_especialista_valido(self):
        sin_sesion = self.cliente.application.test_client().post(
            "/api/mensajes/conversaciones",
            json={"especialista_id": 41},
        )
        no_encontrado = self.cliente.post(
            "/api/mensajes/conversaciones",
            json={"especialista_id": 99},
        )
        id_invalido = self.cliente.post(
            "/api/mensajes/conversaciones",
            json={"especialista_id": True},
        )
        indicador_invalido = self.cliente.post(
            "/api/mensajes/conversaciones",
            json={"especialista_id": 41, "nueva": "sí"},
        )

        self.assertEqual(sin_sesion.status_code, 401)
        self.assertEqual(no_encontrado.status_code, 404)
        self.assertEqual(id_invalido.status_code, 400)
        self.assertEqual(indicador_invalido.status_code, 400)

    def test_envia_y_elimina_mensaje_en_servidor(self):
        conversaciones = self.cliente.get("/api/mensajes").get_json()
        conversacion_id = conversaciones[0]["id"]

        creado = self.cliente.post(
            "/api/mensajes",
            json={
                "conversacion_id": conversacion_id,
                "texto": "Confirmo la visita de mañana.",
            },
        )
        self.assertEqual(creado.status_code, 201)
        mensaje_id = creado.get_json()["id"]

        eliminado = self.cliente.delete(f"/api/mensajes/{mensaje_id}")
        self.assertEqual(eliminado.status_code, 204)
        mensajes_actualizados = self.cliente.get("/api/mensajes").get_json()
        ids = {
            mensaje["id"]
            for conversacion in mensajes_actualizados
            for mensaje in conversacion["mensajes"]
        }
        self.assertNotIn(mensaje_id, ids)

    def test_cuenta_distinta_no_puede_eliminar_el_mensaje(self):
        conversaciones = self.cliente.get("/api/mensajes").get_json()
        mensaje = next(
            mensaje
            for conversacion in conversaciones
            for mensaje in conversacion["mensajes"]
            if mensaje["de"] == "yo"
        )
        otro_cliente = self.cliente.application.test_client()
        with otro_cliente.session_transaction() as sesion:
            sesion["cuenta_id"] = 18

        respuesta = otro_cliente.delete(f"/api/mensajes/{mensaje['id']}")

        self.assertEqual(respuesta.status_code, 404)

    def test_no_permite_eliminar_mensaje_recibido(self):
        conversaciones = self.cliente.get("/api/mensajes").get_json()
        mensaje_recibido = next(
            mensaje
            for conversacion in conversaciones
            for mensaje in conversacion["mensajes"]
            if mensaje["de"] == "otro"
        )

        respuesta = self.cliente.delete(
            f"/api/mensajes/{mensaje_recibido['id']}"
        )

        self.assertEqual(respuesta.status_code, 403)


if __name__ == "__main__":
    unittest.main()
