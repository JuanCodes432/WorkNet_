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


if __name__ == "__main__":
    unittest.main()
