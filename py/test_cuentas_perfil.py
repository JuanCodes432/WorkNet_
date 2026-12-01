from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from api import create_app
from cuentas.cuenta_gestion import _normalizar_perfil


class TiposPerfilTests(unittest.TestCase):
    def test_cliente_no_necesita_profesion_ni_formacion(self):
        perfil = _normalizar_perfil({
            "accountType": "client",
            "name": "Cliente de prueba",
            "city": "Popayán, Cauca",
        })

        self.assertEqual(perfil["profession"], "")
        self.assertEqual(perfil["university"], "")

    def test_especialista_no_necesita_estudios_universitarios(self):
        perfil = _normalizar_perfil({
            "accountType": "specialist",
            "name": "Especialista de prueba",
            "profession": "Plomero",
            "city": "Cali, Valle del Cauca",
        })

        self.assertEqual(perfil["university"], "")

    def test_especialista_sigue_necesitando_profesion(self):
        with self.assertRaisesRegex(ValueError, "profesión es obligatoria"):
            _normalizar_perfil({
                "accountType": "specialist",
                "name": "Especialista de prueba",
                "city": "Cali, Valle del Cauca",
            })


class RegistroCuentaTests(unittest.TestCase):
    def setUp(self):
        self.directorio_temporal = tempfile.TemporaryDirectory()
        self.data_patcher = patch(
            "almacenamiento.DATA_DIR",
            Path(self.directorio_temporal.name) / "data",
        )
        self.data_patcher.start()
        self.addCleanup(self.data_patcher.stop)
        self.addCleanup(self.directorio_temporal.cleanup)
        app = create_app()
        app.config["TESTING"] = True
        self.cliente = app.test_client()

    def registrar(self, account_type=None):
        perfil = {
            "name": "Cuenta de prueba",
            "profession": "Profesión no profesional",
            "city": "Popayán, Cauca",
        }
        if account_type is not None:
            perfil["accountType"] = account_type
        return self.cliente.post(
            "/api/accounts",
            json={
                "email": "persona@example.test",
                "password": "contrasena-temporal-segura",
                "profile": perfil,
            },
        )

    def test_usuario_normal_con_profesion_no_se_publica_como_especialista(self):
        respuesta = self.registrar()

        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(respuesta.get_json()["accountType"], "client")
        perfiles = self.cliente.get("/api/especialistas").get_json()
        self.assertEqual(perfiles, [])

    def test_registro_explicito_de_especialista_si_se_publica(self):
        respuesta = self.registrar("specialist")

        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(respuesta.get_json()["accountType"], "specialist")
        perfiles = self.cliente.get("/api/especialistas").get_json()
        self.assertEqual(len(perfiles), 1)
        self.assertEqual(perfiles[0]["nombre"], "Cuenta de prueba")


if __name__ == "__main__":
    unittest.main()
