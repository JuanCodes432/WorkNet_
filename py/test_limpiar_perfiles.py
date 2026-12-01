import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import almacenamiento
from limpiar_perfiles import limpiar_perfiles


class LimpiarPerfilesTests(unittest.TestCase):
    def setUp(self):
        self.directorio_temporal = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.directorio_temporal.name) / "data"
        self.data_dir.mkdir()
        self.data_patcher = patch("almacenamiento.DATA_DIR", self.data_dir)
        self.data_patcher.start()
        self.addCleanup(self.data_patcher.stop)
        self.addCleanup(self.directorio_temporal.cleanup)
        self._guardar("cuentas", [
            {
                "id": 1,
                "email": "cliente@example.test",
                "profile": {
                    "name": "Perfil legacy",
                    "profession": "Profesión de cliente",
                    "city": "Popayán",
                },
            },
            {
                "id": 2,
                "email": "specialist@example.test",
                "profile": {
                    "accountType": "specialist",
                    "name": "Perfil vigente",
                    "profession": "Electricista",
                    "city": "Cali",
                },
            },
        ])
        self._guardar("especialistas", [
            {
                "id": 1,
                "nombre": "Perfil usado",
                "profesion": "Electricista",
                "ciudad": "Popayán",
            },
            {
                "id": 2,
                "nombre": "Perfil sin uso",
                "profesion": "Carpintero",
                "ciudad": "Cali",
            },
        ])
        self._guardar("contratos", [
            {"id": 10, "especialista_id": 1, "especialista": "Perfil usado"},
            {"id": 11, "especialista_id": 11, "especialista": "Perfil legacy"},
        ])
        self._guardar("resenas", [
            {"id": 20, "contrato_id": 10, "especialista": "Perfil usado"},
            {"id": 21, "contrato_id": 11, "especialista": "Perfil legacy"},
        ])
        self._guardar("mensajes", [
            {
                "tipo": "conversacion",
                "conversacion_id": "chat-static",
                "especialista_id": 1,
            },
            {
                "tipo": "conversacion",
                "conversacion_id": "chat-legacy",
                "especialista_id": 11,
                "especialista_cuenta_id": 1,
            },
        ])
        self._guardar("contadores", {})

    def _guardar(self, nombre, datos):
        ruta = self.data_dir / f"{nombre}.json"
        ruta.write_text(
            json.dumps(datos, ensure_ascii=False),
            encoding="utf-8",
        )

    def _leer(self, nombre):
        return almacenamiento.cargar(nombre)

    def test_simulacion_no_modifica_datos(self):
        antes = {
            ruta.name: ruta.read_bytes()
            for ruta in self.data_dir.iterdir()
        }

        plan = limpiar_perfiles(simular=True)

        despues = {
            ruta.name: ruta.read_bytes()
            for ruta in self.data_dir.iterdir()
        }
        self.assertEqual(antes, despues)
        self.assertEqual(plan["decisiones"][1]["accion"], "archivar")
        self.assertEqual(plan["decisiones"][2]["accion"], "eliminar")
        self.assertEqual(plan["decisiones"][11]["accion"], "archivar")

    def test_preserva_referencias_y_repetir_limpieza_no_cambia_datos(self):
        limpiar_perfiles()

        especialistas = self._leer("especialistas")
        self.assertEqual(
            [perfil["id"] for perfil in especialistas],
            [1],
        )
        self.assertTrue(especialistas[0]["archived"])
        cuentas = self._leer("cuentas")
        perfil_legacy = cuentas[0]["profile"]
        self.assertEqual(perfil_legacy["accountType"], "client")
        self.assertTrue(perfil_legacy["specialistArchived"])
        self.assertEqual(len(self._leer("contratos")), 2)
        self.assertEqual(len(self._leer("resenas")), 2)
        self.assertEqual(len(self._leer("mensajes")), 2)

        antes = {
            nombre: (self.data_dir / f"{nombre}.json").read_bytes()
            for nombre in ("cuentas", "especialistas")
        }
        segundo_plan = limpiar_perfiles()
        despues = {
            nombre: (self.data_dir / f"{nombre}.json").read_bytes()
            for nombre in ("cuentas", "especialistas")
        }

        self.assertEqual(segundo_plan["decisiones"], {})
        self.assertEqual(antes, despues)


if __name__ == "__main__":
    unittest.main()
