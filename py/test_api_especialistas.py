import unittest
from unittest.mock import patch

from api import create_app


class ApiEspecialistasTests(unittest.TestCase):
    def setUp(self):
        self.especialistas = [
            {
                "id": 41,
                "nombre": "Ana Martínez",
                "profesion": "Plomera",
                "ciudad": "Popayán, Cauca",
                "descripcion": "Reparación de tuberías y fugas.",
                "perfil": {
                    "university": "SENA",
                    "about": ["Experiencia en reparaciones para el hogar."],
                    "interests": ["Plomería residencial"],
                },
            }
        ]
        self.cargar_patch = patch(
            "contratos.contrato_rutas.almacenamiento.cargar",
            return_value=self.especialistas,
        )
        self.cargar_patch.start()
        self.addCleanup(self.cargar_patch.stop)

        app = create_app()
        app.config["TESTING"] = True
        self.cliente = app.test_client()

    def test_perfil_publico_entrega_esquema_y_datos_del_especialista(self):
        respuesta = self.cliente.get("/api/especialistas/41/perfil")

        self.assertEqual(respuesta.status_code, 200)
        perfil = respuesta.get_json()
        self.assertEqual(perfil["name"], "Ana Martínez")
        self.assertEqual(perfil["accountType"], "specialist")
        self.assertEqual(perfil["specialistId"], 41)
        self.assertEqual(perfil["university"], "SENA")
        self.assertEqual(
            perfil["about"],
            ["Experiencia en reparaciones para el hogar."],
        )
        self.assertEqual(perfil["profession"], "Plomera")
        self.assertIn("education", perfil)
        self.assertIn("experience", perfil)
        self.assertIn("punctuality", perfil)
        self.assertEqual(respuesta.headers["Cache-Control"], "no-store")

    def test_perfil_publico_inexistente_devuelve_404(self):
        respuesta = self.cliente.get("/api/especialistas/99/perfil")

        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(
            respuesta.get_json()["error"],
            "No se encontró el perfil profesional.",
        )

    def test_lista_publica_incluye_perfiles_creados_y_su_foto(self):
        cuentas = [
            {
                "id": 8,
                "email": "privado@example.com",
                "password_hash": "no-debe-publicarse",
                "profile": {
                    "accountType": "specialist",
                    "name": "Lucía Rojas",
                    "profession": "Electricista",
                    "city": "Cali, Valle del Cauca",
                    "university": "SENA",
                    "photoUrl": "/profile-photos/lucia.png",
                    "about": ["Instalación y reparación eléctrica."],
                },
            }
        ]
        with patch(
            "contratos.contrato_rutas.almacenamiento.cargar",
            side_effect=lambda nombre: (
                self.especialistas if nombre == "especialistas" else cuentas
            ),
        ):
            respuesta = self.cliente.get("/api/especialistas")
            perfil_respuesta = self.cliente.get("/api/especialistas/49/perfil")
            busqueda_respuesta = self.cliente.get(
                "/api/especialistas/match?q=electricidad"
            )

        self.assertEqual(respuesta.status_code, 200)
        resultados = respuesta.get_json()
        lucia = next(perfil for perfil in resultados if perfil["nombre"] == "Lucía Rojas")
        self.assertEqual(lucia["id"], 49)
        self.assertEqual(lucia["foto"], "/profile-photos/lucia.png")
        self.assertTrue(lucia["puede_recibir_mensajes"])
        self.assertNotIn("email", lucia)
        self.assertNotIn("password_hash", lucia)
        self.assertEqual(respuesta.headers["Cache-Control"], "no-store")
        self.assertEqual(perfil_respuesta.status_code, 200)
        self.assertEqual(
            perfil_respuesta.get_json()["photoUrl"],
            "/profile-photos/lucia.png",
        )
        self.assertIn(
            "Lucía Rojas",
            {perfil["nombre"] for perfil in busqueda_respuesta.get_json()},
        )

    def test_perfil_publico_usa_la_foto_del_perfil_creado(self):
        self.especialistas[0]["foto"] = "/profile-photos/ana.png"
        respuesta = self.cliente.get("/api/especialistas/41/perfil")

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.get_json()["photoUrl"], "/profile-photos/ana.png")

    def test_lista_indica_y_separa_el_perfil_de_la_cuenta_activa(self):
        cuentas = [{
            "id": 8,
            "email": "privado@example.com",
            "password_hash": "no-debe-publicarse",
            "profile": {
                "accountType": "specialist",
                "name": "Lucía Rojas",
                "profession": "Electricista",
                "city": "Cali, Valle del Cauca",
                "university": "",
            },
        }]
        with self.cliente.session_transaction() as sesion:
            sesion["cuenta_id"] = 8
        with patch(
            "contratos.contrato_rutas.almacenamiento.cargar",
            side_effect=lambda nombre: (
                self.especialistas if nombre == "especialistas" else cuentas
            ),
        ):
            respuesta = self.cliente.get("/api/especialistas")

        perfiles = respuesta.get_json()
        lucia = next(perfil for perfil in perfiles if perfil["nombre"] == "Lucía Rojas")
        ana = next(perfil for perfil in perfiles if perfil["nombre"] == "Ana Martínez")
        self.assertTrue(lucia["es_mi_perfil"])
        self.assertFalse(ana["es_mi_perfil"])

    def test_cliente_sin_profesion_no_se_publica_como_especialista(self):
        cuentas = [{
            "id": 8,
            "profile": {
                "accountType": "client",
                "name": "Cliente de prueba",
                "profession": "",
                "city": "Cali, Valle del Cauca",
            },
        }]
        with patch(
            "contratos.contrato_rutas.almacenamiento.cargar",
            side_effect=lambda nombre: (
                self.especialistas if nombre == "especialistas" else cuentas
            ),
        ):
            respuesta = self.cliente.get("/api/especialistas")

        self.assertNotIn(
            "Cliente de prueba",
            {perfil["nombre"] for perfil in respuesta.get_json()},
        )


if __name__ == "__main__":
    unittest.main()
