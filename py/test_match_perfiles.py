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

    def test_solicitud_especifica_con_sinonimos_recomienda_el_oficio_correcto(self):
        casos = (
            ("El lavaplatos está tapado", "Plomero"),
            ("El breaker se dispara y se va la energía", "Electricista"),
            ("Mi portátil está lento y necesito arreglarlo", "Ingeniero de sistemas"),
        )
        for solicitud, profesion in casos:
            with self.subTest(solicitud=solicitud):
                resultados = buscar_perfiles(solicitud, self.perfiles)
                self.assertEqual(resultados[0]["profesion"], profesion)

    def test_solicitud_vaga_de_hogar_devuelve_oficios_del_hogar(self):
        resultados = buscar_perfiles(
            "Necesito ayuda con un arreglo en casa",
            self.perfiles,
        )

        self.assertEqual(
            {perfil["nombre"] for perfil in resultados},
            {"Carlos", "Ana", "Elena"},
        )

    def test_solicitud_general_devuelve_todos_los_perfiles(self):
        resultados = buscar_perfiles(
            "Busco un profesional para resolver un problema",
            self.perfiles,
        )

        self.assertEqual(
            {perfil["nombre"] for perfil in resultados},
            {"Carlos", "Ana", "Elena", "David"},
        )

    def test_solicitud_sin_coincidencias_no_recomienda_perfiles(self):
        resultados = buscar_perfiles("Receta de cocina", self.perfiles)

        self.assertEqual(resultados, [])


if __name__ == "__main__":
    unittest.main()
