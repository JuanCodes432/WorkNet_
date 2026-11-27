import unittest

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


if __name__ == "__main__":
    unittest.main()
