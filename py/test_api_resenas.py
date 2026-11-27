import unittest
from unittest.mock import patch

from api import create_app


class ApiResenasTests(unittest.TestCase):
    def setUp(self):
        app = create_app()
        app.config["TESTING"] = True
        self.cliente = app.test_client()

    def test_consultar_resenas_por_id_publico_del_especialista(self):
        with (
            patch(
                "resenas.resena_rutas.buscar_especialista",
                return_value={"nombre": "Ana Martínez"},
            ),
            patch(
                "resenas.resena_rutas.fn_consultar_resenas_especialista",
                return_value=[],
            ) as consultar,
        ):
            respuesta = self.cliente.get("/api/resenas?especialista_id=41")

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.get_json(), [])
        consultar.assert_called_once_with("Ana Martínez")

    def test_id_de_especialista_no_valido_devuelve_error(self):
        respuesta = self.cliente.get("/api/resenas?especialista_id=abc")

        self.assertEqual(respuesta.status_code, 400)

    def test_crear_resena_sin_sesion_devuelve_401(self):
        respuesta = self.cliente.post(
            "/api/resenas",
            json={
                "contrato_id": 1,
                "calificacion": 5,
                "comentario": "Buen servicio.",
            },
        )

        self.assertEqual(respuesta.status_code, 401)

    def test_pagina_global_de_resenas_redirige_al_perfil(self):
        respuesta = self.cliente.get("/resenas")

        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(
            respuesta.headers["Location"],
            "/Perfil%20Profesional/Perfil_Profesional.html",
        )
