import unittest
from types import SimpleNamespace
from unittest.mock import patch

from resenas.resena_gestion import fn_crear_resena


class ResenaChatTests(unittest.TestCase):
    def crear_contrato(self, origen, estado):
        return SimpleNamespace(
            id=501,
            cliente="Cliente",
            especialista="Especialista",
            origen=origen,
            estado=estado,
        )

    def crear_resena_para(self, contrato):
        with (
            patch(
                "resenas.resena_gestion.fn_consultar_contrato",
                return_value=contrato,
            ),
            patch(
                "resenas.resena_gestion.almacenamiento.cargar",
                return_value=[],
            ),
            patch(
                "resenas.resena_gestion.almacenamiento.siguiente_id",
                return_value=1,
            ),
            patch("resenas.resena_gestion.almacenamiento.guardar"),
        ):
            return fn_crear_resena(
                contrato.id,
                contrato.cliente,
                5,
                "El servicio quedó muy bien.",
            )

    def test_servicio_chat_pendiente_no_admite_resena(self):
        contrato = self.crear_contrato("chat", "pendiente")

        with self.assertRaisesRegex(ValueError, "completados"):
            self.crear_resena_para(contrato)

    def test_servicio_chat_completado_admite_resena(self):
        contrato = self.crear_contrato("chat", "completado")

        resena = self.crear_resena_para(contrato)

        self.assertEqual(resena.contrato_id, contrato.id)

    def test_contratos_anteriores_y_demo_conservan_regla_previa(self):
        for origen in ("anterior", "demo"):
            with self.subTest(origen=origen):
                resena = self.crear_resena_para(
                    self.crear_contrato(origen, "pendiente")
                )

                self.assertEqual(resena.contrato_id, 501)


if __name__ == "__main__":
    unittest.main()
