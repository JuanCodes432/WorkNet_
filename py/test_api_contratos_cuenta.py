import unittest
from unittest.mock import patch

from api import create_app


class ContratoPrueba:
    def __init__(self):
        self.id = 501
        self.cliente_id = 17
        self.especialista_id = 41
        self.cliente = "Cliente"
        self.especialista = "Especialista"
        self.servicio = "Plomería"
        self.precio = 80000
        self.descripcion = ""
        self.estado = "pendiente"
        self.fecha_creacion = "2026-11-27 12:00:00"
        self.fecha_acordada = None
        self.fecha_actualizacion = self.fecha_creacion

    def a_diccionario(self):
        return {
            "id": self.id,
            "cliente_id": self.cliente_id,
            "especialista_id": self.especialista_id,
            "cliente": self.cliente,
            "especialista": self.especialista,
            "servicio": self.servicio,
            "precio": self.precio,
            "descripcion": self.descripcion,
            "estado": self.estado,
            "fecha_creacion": self.fecha_creacion,
            "fecha_acordada": self.fecha_acordada,
            "fecha_actualizacion": self.fecha_actualizacion,
        }


class ApiContratosCuentaTests(unittest.TestCase):
    def setUp(self):
        app = create_app()
        app.config["TESTING"] = True
        self.cliente = app.test_client()
        with self.cliente.session_transaction() as sesion:
            sesion["cuenta_id"] = 18
        self.contrato = ContratoPrueba()
        self.especialista = {"_cuenta_id": 18}

    def test_historial_del_especialista_incluye_solicitudes_recibidas(self):
        with (
            patch(
                "contratos.contrato_rutas.fn_historial_contratos",
                return_value=[self.contrato],
            ),
            patch(
                "contratos.contrato_rutas.buscar_especialista",
                return_value=self.especialista,
            ),
        ):
            respuesta = self.cliente.get("/api/me/contratos")

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.get_json()[0]["mi_rol"], "especialista")

    def test_especialista_agrega_descripcion_acepta_y_finaliza_servicio(self):
        def modificar(_contrato_id, p_descripcion=None, **_kwargs):
            self.contrato.descripcion = p_descripcion
            return self.contrato

        def cambiar_estado(_contrato_id, estado):
            self.contrato.estado = estado
            return self.contrato

        with (
            patch(
                "contratos.contrato_rutas.fn_consultar_contrato",
                return_value=self.contrato,
            ),
            patch(
                "contratos.contrato_rutas.buscar_especialista",
                return_value=self.especialista,
            ),
            patch(
                "contratos.contrato_rutas.fn_modificar_contrato",
                side_effect=modificar,
            ),
            patch(
                "contratos.contrato_rutas.fn_cambiar_estado_contrato",
                side_effect=cambiar_estado,
            ),
        ):
            aceptado = self.cliente.patch(
                "/api/me/contratos/501",
                json={
                    "descripcion": "Reparación de una fuga en la cocina.",
                    "estado": "activo",
                },
            )
            completado = self.cliente.patch(
                "/api/me/contratos/501",
                json={
                    "descripcion": "Reparación de una fuga en la cocina.",
                    "estado": "completado",
                },
            )

        self.assertEqual(aceptado.status_code, 200)
        self.assertEqual(aceptado.get_json()["estado"], "activo")
        self.assertEqual(completado.status_code, 200)
        self.assertEqual(completado.get_json()["estado"], "completado")

    def test_no_se_puede_finalizar_sin_descripcion_del_especialista(self):
        with (
            patch(
                "contratos.contrato_rutas.fn_consultar_contrato",
                return_value=self.contrato,
            ),
            patch(
                "contratos.contrato_rutas.buscar_especialista",
                return_value=self.especialista,
            ),
        ):
            respuesta = self.cliente.patch(
                "/api/me/contratos/501",
                json={"estado": "activo"},
            )

        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("descripción", respuesta.get_json()["error"])

    def test_rutas_antiguas_de_recibos_no_crean_recibos(self):
        for ruta in ("/contrato", "/historial-contratos"):
            respuesta = self.cliente.get(ruta)
            self.assertEqual(respuesta.status_code, 302)
            self.assertEqual(respuesta.headers["Location"], "/historial-servicios")

        respuesta = self.cliente.post(
            "/api/contratos/recibo",
            json={"cliente": "Cliente", "especialista": "Especialista"},
        )
        self.assertEqual(respuesta.status_code, 404)

    def test_cliente_descarga_recibo_pdf_al_completarse_el_servicio(self):
        self.contrato.estado = "completado"
        with self.cliente.session_transaction() as sesion:
            sesion["cuenta_id"] = 17
        with (
            patch(
                "contratos.contrato_rutas.fn_consultar_contrato",
                return_value=self.contrato,
            ),
            patch(
                "contratos.contrato_rutas.generar_pdf_recibo",
                return_value=b"%PDF-1.4\n",
            ) as generar_pdf,
        ):
            respuesta = self.cliente.get("/api/me/contratos/501/recibo")

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.mimetype, "application/pdf")
        self.assertIn(
            "recibo-worknet-501.pdf",
            respuesta.headers["Content-Disposition"],
        )
        self.assertEqual(respuesta.data, b"%PDF-1.4\n")
        self.assertEqual(generar_pdf.call_args.args[1], 501)

    def test_no_se_descarga_recibo_antes_de_completar_el_servicio(self):
        with self.cliente.session_transaction() as sesion:
            sesion["cuenta_id"] = 17
        with patch(
            "contratos.contrato_rutas.fn_consultar_contrato",
            return_value=self.contrato,
        ):
            respuesta = self.cliente.get("/api/me/contratos/501/recibo")

        self.assertEqual(respuesta.status_code, 409)

    def test_especialista_no_puede_descargar_recibo_del_cliente(self):
        self.contrato.estado = "completado"
        with (
            patch(
                "contratos.contrato_rutas.fn_consultar_contrato",
                return_value=self.contrato,
            ),
            patch(
                "contratos.contrato_rutas.buscar_especialista",
                return_value=self.especialista,
            ),
        ):
            respuesta = self.cliente.get("/api/me/contratos/501/recibo")

        self.assertEqual(respuesta.status_code, 403)


if __name__ == "__main__":
    unittest.main()
