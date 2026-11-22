import unittest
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

    def test_consulta_inicial_crea_conversaciones_demo(self):
        respuesta = self.cliente.get("/api/mensajes")

        self.assertEqual(respuesta.status_code, 200)
        conversaciones = respuesta.get_json()
        self.assertEqual(len(conversaciones), 2)
        self.assertTrue(conversaciones[0]["mensajes"])

    def test_consulta_requiere_sesion(self):
        respuesta = self.cliente.application.test_client().get("/api/mensajes")

        self.assertEqual(respuesta.status_code, 401)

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
