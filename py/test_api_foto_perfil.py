import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from api import create_app


class ApiFotoPerfilTests(unittest.TestCase):
    def setUp(self):
        self.directorio_temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.directorio_temporal.cleanup)
        self.ruta_fotos = Path(self.directorio_temporal.name)
        app = create_app()
        app.config["TESTING"] = True
        self.cliente = app.test_client()

    def _solicitud(self, imagen, nombre="rostro.png"):
        return {
            "email": "profesional@example.com",
            "password": "contrasena-segura-123",
            "profile": json.dumps({
                "name": "Lucía Rojas",
                "profession": "Electricista",
                "city": "Cali, Valle del Cauca",
                "university": "SENA",
            }),
            "photo": (io.BytesIO(imagen), nombre),
        }

    def test_crear_perfil_guarda_y_publica_la_foto(self):
        perfil_creado = {}

        def crear_cuenta(email, password, perfil):
            perfil_creado.update(perfil)
            return SimpleNamespace(id=17, perfil=perfil)

        with (
            patch("cuentas.cuenta_rutas.PROFILE_PHOTOS_DIR", self.ruta_fotos),
            patch("api.PROFILE_PHOTOS_DIR", self.ruta_fotos),
            patch("cuentas.cuenta_rutas.fn_crear_cuenta", side_effect=crear_cuenta),
        ):
            respuesta = self.cliente.post(
                "/api/accounts",
                data=self._solicitud(b"\x89PNG\r\n\x1a\ncontenido"),
                content_type="multipart/form-data",
            )
            foto_url = respuesta.get_json()["photoUrl"]
            with self.cliente.get(foto_url) as foto:
                self.assertEqual(foto.status_code, 200)
                self.assertEqual(foto.data, b"\x89PNG\r\n\x1a\ncontenido")

        self.assertEqual(respuesta.status_code, 201)
        self.assertTrue(foto_url.startswith("/profile-photos/"))
        self.assertEqual(perfil_creado["photoUrl"], foto_url)

    def test_rechaza_archivos_que_no_son_imagenes_soportadas(self):
        with patch("cuentas.cuenta_rutas.fn_crear_cuenta") as crear_cuenta:
            respuesta = self.cliente.post(
                "/api/accounts",
                data=self._solicitud(b"<svg>no es una foto</svg>", "rostro.svg"),
                content_type="multipart/form-data",
            )

        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("JPG, PNG o WebP", respuesta.get_json()["error"])
        crear_cuenta.assert_not_called()


if __name__ == "__main__":
    unittest.main()
