import unittest

from match_perfiles import buscar_perfiles


class BuscarPerfilesTests(unittest.TestCase):
    def setUp(self):
        self.perfiles = [
            {
                "nombre": "Carlos",
                "profesion": "Plomero",
                "descripcion": "Reparación de tuberías y fugas",
            },
            {
                "nombre": "Ana",
                "profesion": "Plomera",
                "descripcion": "Instalación de lavamanos y desagües",
            },
            {
                "nombre": "Elena",
                "profesion": "Electricista",
                "descripcion": "Instalaciones y reparaciones eléctricas",
            },
            {
                "nombre": "David",
                "profesion": "Ingeniero de sistemas",
                "descripcion": "Soporte técnico y software",
            },
        ]

    def test_solicitud_de_tuberia_recomienda_plomero(self):
        resultados = buscar_perfiles(
            "Se me da\u00f1\u00f3 un tubo",
            self.perfiles,
        )

        self.assertEqual(resultados[0]["profesion"], "Plomero")

    def test_solicitud_de_plomeria_devuelve_varios_perfiles(self):
        resultados = buscar_perfiles(
            "Se me da\u00f1\u00f3 un tubo",
            self.perfiles,
        )

        self.assertEqual(
            {perfil["nombre"] for perfil in resultados},
            {"Carlos", "Ana"},
        )

    def test_busqueda_por_categoria_tambien_encuentra_perfiles(self):
        resultados = buscar_perfiles(
            "Necesito un servicio de electricidad",
            self.perfiles,
        )

        self.assertEqual(resultados[0]["profesion"], "Electricista")

    def test_solicitud_electrica_recomienda_electricista(self):
        resultados = buscar_perfiles(
            "No tengo luz, creo que fall\u00f3 un cable",
            self.perfiles,
        )

        self.assertEqual(resultados[0]["profesion"], "Electricista")

    def test_solicitud_sin_coincidencias_no_recomienda_perfiles(self):
        resultados = buscar_perfiles("Receta de cocina", self.perfiles)

        self.assertEqual(resultados, [])

    def test_busqueda_explicita_por_plomero_solo_devuelve_plomeros(self):
        resultados = buscar_perfiles("Necesito un plomero", self.perfiles)

        self.assertEqual(
            {perfil["nombre"] for perfil in resultados},
            {"Carlos", "Ana"},
        )

    def test_busqueda_explicita_por_electricista_solo_devuelve_electricista(self):
        resultados = buscar_perfiles("Busco electricistas", self.perfiles)

        self.assertEqual(
            [perfil["nombre"] for perfil in resultados],
            ["Elena"],
        )

    def test_busqueda_explicita_por_ingeniero_solo_devuelve_tecnologia(self):
        resultados = buscar_perfiles(
            "Necesito un ingeniero de sistemas",
            self.perfiles,
        )

        self.assertEqual(
            [perfil["nombre"] for perfil in resultados],
            ["David"],
        )


if __name__ == "__main__":
    unittest.main()
