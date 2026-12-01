import copy
import unittest
from unittest.mock import patch

import almacenamiento


class AlmacenamientoTests(unittest.TestCase):
    def test_guardar_varios_restaura_el_primer_archivo_si_falla_el_siguiente(self):
        estado = {
            "contratos": [{"id": 10}],
            "mensajes": [{"id": "anterior"}],
        }
        error_al_guardar_mensajes = True

        def cargar(nombre):
            return copy.deepcopy(estado[nombre])

        def guardar(nombre, datos):
            nonlocal error_al_guardar_mensajes
            if nombre == "mensajes" and error_al_guardar_mensajes:
                error_al_guardar_mensajes = False
                raise OSError("No se pudo guardar el archivo")
            estado[nombre] = copy.deepcopy(datos)

        with (
            patch("almacenamiento.cargar", side_effect=cargar),
            patch("almacenamiento.guardar", side_effect=guardar),
        ):
            with self.assertRaises(OSError):
                almacenamiento.guardar_varios({
                    "contratos": [{"id": 11}],
                    "mensajes": [{"id": "nuevo"}],
                })

        self.assertEqual(estado["contratos"], [{"id": 10}])
        self.assertEqual(estado["mensajes"], [{"id": "anterior"}])


if __name__ == "__main__":
    unittest.main()
