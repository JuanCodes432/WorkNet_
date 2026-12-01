import re
import unittest
from unittest.mock import patch

from api import create_app
from contratos.contrato_pdf import generar_pdf_recibo
from contratos.contrato_historial import fn_historial_contratos


def texto_desde_pdf(pdf):
    return re.sub(
        r"\\([0-7]{3})",
        lambda coincidencia: chr(int(coincidencia.group(1), 8)),
        pdf.decode("cp1252", errors="ignore"),
    )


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
        self.origen = "anterior"
        self.conversacion_id = None
        self.propuesta_id = None
        self.fecha_aceptacion = None
        self.fecha_finalizacion = None
        self.lugar = ""
        self.condiciones = ""
        self.informe = None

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
            "origen": self.origen,
            "conversacion_id": self.conversacion_id,
            "propuesta_id": self.propuesta_id,
            "fecha_aceptacion": self.fecha_aceptacion,
            "fecha_finalizacion": self.fecha_finalizacion,
            "lugar": self.lugar,
            "condiciones": self.condiciones,
            "informe": self.informe,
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

    def test_ruta_antigua_de_contrato_redirige_al_historial_de_servicios(self):
        respuesta = self.cliente.get("/contrato")

        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta.headers["Location"], "/historial-servicios")

    def test_historial_de_recibos_sirve_su_pagina(self):
        respuesta = self.cliente.get("/historial-contratos")

        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("Historial de recibos", respuesta.get_data(as_text=True))
        respuesta.close()

    def _datos_recibo(self):
        return {
            "cliente": "Cliente",
            "especialista": "Especialista",
            "servicio": "Plomería",
            "alcance": "Reparación de una fuga",
            "fecha": "2026-12-01",
            "hora": "10:30",
            "direccion": "Calle 10",
            "precio": 80000,
            "condiciones": "Materiales incluidos",
        }

    def test_generar_recibo_no_crea_un_servicio_fuera_del_chat(self):
        with patch(
            "contratos.contrato_rutas.fn_crear_contrato",
        ) as crear_contrato:
            respuesta = self.cliente.post(
                "/api/contratos/recibo",
                json=self._datos_recibo(),
            )

        self.assertEqual(respuesta.status_code, 409)
        self.assertIn("propuesta", respuesta.get_json()["error"])
        crear_contrato.assert_not_called()

    def test_exportar_recibo_no_crea_otro_acuerdo(self):
        with (
            patch(
                "contratos.contrato_rutas.fn_obtener_perfil",
                return_value={"name": "Cliente"},
            ),
            patch(
                "contratos.contrato_rutas.fn_crear_contrato",
            ) as crear_contrato,
            patch(
                "contratos.contrato_rutas.generar_pdf_recibo",
                return_value=b"%PDF-1.4\n",
            ) as generar_pdf,
        ):
            respuesta = self.cliente.post(
                "/api/contratos/recibo/pdf",
                json=self._datos_recibo(),
            )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.mimetype, "application/pdf")
        self.assertEqual(respuesta.data, b"%PDF-1.4\n")
        crear_contrato.assert_not_called()
        self.assertEqual(generar_pdf.call_args.args[1], "BORRADOR")

    def test_pdf_de_acuerdo_no_lo_presenta_como_servicio_completado(self):
        datos = {
            "cliente": "Cliente",
            "especialista": "Especialista",
            "servicio": "Plomería",
            "precio": 80000,
        }
        pdf = generar_pdf_recibo(datos, "BORRADOR", servicio_completado=False)
        pdf_completado = generar_pdf_recibo(datos, 501)

        self.assertIn(b"ACUERDO DE SERVICIO", pdf)
        self.assertIn(b"Su generaci", pdf)
        self.assertNotIn(b"CONSTANCIA DE SERVICIO COMPLETADO", pdf)
        self.assertIn(b"CONSTANCIA DE SERVICIO COMPLETADO", pdf_completado)

    def test_pdf_profesional_aplica_diseno_y_pagina_texto_largo(self):
        datos = {
            "cliente": "Cliente",
            "especialista": "Especialista",
            "servicio": "Plomería",
            "precio": 80000,
            "alcance": "Revisar y reparar la instalación. " * 120,
        }

        pdf = generar_pdf_recibo(datos, "BORRADOR", servicio_completado=False)
        texto_pdf = texto_desde_pdf(pdf)

        self.assertGreaterEqual(pdf.count(b"/Type /Page\n"), 2)
        self.assertIn(b"re f", pdf)
        self.assertIn("Página 1", texto_pdf)
        self.assertIn("Alcance del servicio", texto_pdf)

    def test_pdf_recibo_chat_incluye_acuerdo_confirmaciones_y_negociacion(self):
        pdf = generar_pdf_recibo({
            "cliente": "Cliente de prueba",
            "especialista": "Especialista de prueba",
            "servicio": "Diseño de identidad visual",
            "alcance": "Logotipo y aplicaciones para redes sociales",
            "fecha": "2026-12-01",
            "lugar": "Popayán, Cauca",
            "condiciones": "Incluye dos rondas de ajustes.",
            "precio": 1250000,
            "fecha_aceptacion": "2026-11-30T10:00:00+00:00",
            "fecha_confirmacion_cliente": "2026-12-02T10:00:00+00:00",
            "fecha_confirmacion_especialista": "2026-12-02T11:00:00+00:00",
            "fecha_finalizacion": "2026-12-02T11:00:00+00:00",
            "negociacion": [{
                "ronda": 1,
                "tipo": "propuesta",
                "autor_rol": "especialista",
                "precio": 1250000,
                "fecha_creacion": "2026-11-30T09:00:00+00:00",
            }],
        }, 501)
        texto_pdf = texto_desde_pdf(pdf)

        for texto in (
            "Recibo de servicio",
            "Número de servicio: #501",
            "Cliente de prueba",
            "Especialista de prueba",
            "Logotipo y aplicaciones",
            "Incluye dos rondas de ajustes.",
            "COP 1.250.000",
            "Confirmación del cliente",
            "Confirmación del especialista",
            "Resumen de la negociación",
            "Este documento registra un acuerdo, no acredita pago ni reemplaza",
            "Página 1",
        ):
            with self.subTest(texto=texto):
                self.assertIn(texto, texto_pdf)

    def test_historial_migra_finalizaciones_chat_legadas(self):
        datos = self.contrato.a_diccionario()
        datos.update({
            "origen": "chat",
            "estado": "completado",
            "especialista_id": 41,
            "fecha_finalizacion": "2026-11-30T10:00:00+00:00",
        })

        with (
            patch(
                "contratos.contrato_historial.almacenamiento.cargar",
                return_value=[datos],
            ),
            patch(
                "contratos.contrato_historial.almacenamiento.guardar",
            ) as guardar,
            patch(
                "contratos.contrato_historial.buscar_especialista",
                return_value={"_cuenta_id": 18},
            ),
        ):
            contrato = fn_historial_contratos()[0]

        self.assertEqual(contrato.confirmacion_cliente_por, 17)
        self.assertEqual(contrato.confirmacion_especialista_por, 18)
        self.assertEqual(
            contrato.confirmacion_cliente_fecha,
            "2026-11-30T10:00:00+00:00",
        )
        self.assertEqual(
            contrato.confirmacion_especialista_fecha,
            "2026-11-30T10:00:00+00:00",
        )
        self.assertTrue(contrato.confirmaciones_legadas)
        guardar.assert_called_once()

    def test_generar_recibo_antiguo_devuelve_conflicto(self):
        with self.cliente.session_transaction() as sesion:
            sesion.clear()

        respuesta = self.cliente.post(
            "/api/contratos/recibo",
            json=self._datos_recibo(),
        )

        self.assertEqual(respuesta.status_code, 409)

    def test_generar_recibo_antiguo_bloquea_antes_de_validar_datos(self):
        datos = self._datos_recibo()
        datos["precio"] = 0

        with patch(
            "contratos.contrato_rutas.fn_crear_contrato"
        ) as crear_contrato:
            respuesta = self.cliente.post("/api/contratos/recibo", json=datos)

        self.assertEqual(respuesta.status_code, 409)
        crear_contrato.assert_not_called()

    def test_ruta_patch_antigua_no_elude_la_doble_confirmacion(self):
        self.contrato.origen = "chat"
        self.contrato.conversacion_id = "conversacion-demo"
        self.contrato.propuesta_id = "propuesta-aceptada"
        self.contrato.fecha_aceptacion = "2026-12-01T10:00:00+00:00"
        self.contrato.lugar = "Popayán, Cauca"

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
            with self.cliente.session_transaction() as sesion:
                sesion["cuenta_id"] = 18
            respuesta = self.cliente.patch(
                "/api/me/contratos/501",
                json={"estado": "completado"},
            )

        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(self.contrato.estado, "pendiente")

    def test_informe_chat_descargable_por_ambos_y_no_por_terceros(self):
        self.contrato.origen = "chat"
        self.contrato.estado = "completado"
        self.contrato.informe = {
            "servicio_id": 501,
            "cliente": "Cliente",
            "especialista": "Especialista",
            "servicio": "Plomería",
            "alcance": "Reparación de una fuga",
            "fecha": "2026-12-01",
            "lugar": "Popayán, Cauca",
            "precio": 80000,
            "fecha_aceptacion": "2026-12-01T10:00:00+00:00",
            "fecha_finalizacion": "2026-12-01 11:00:00",
            "negociacion": [],
            "nota": "Este informe registra un acuerdo.",
        }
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
            especialista = self.cliente.get(
                "/api/me/contratos/501/informe"
            )
            with self.cliente.session_transaction() as sesion:
                sesion["cuenta_id"] = 17
            cliente = self.cliente.get("/api/me/contratos/501/informe")
            with self.cliente.session_transaction() as sesion:
                sesion["cuenta_id"] = 19
            tercero = self.cliente.get("/api/me/contratos/501/informe")

        self.assertEqual(especialista.status_code, 200)
        self.assertEqual(cliente.status_code, 200)
        self.assertEqual(especialista.mimetype, "text/html")
        self.assertIn(
            "informe-servicio-501.html",
            especialista.headers["Content-Disposition"],
        )
        self.assertIn("Este informe registra un acuerdo", especialista.get_data(as_text=True))
        self.assertEqual(tercero.status_code, 403)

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

    def test_recibo_pdf_chat_disponible_a_ambos_participantes_y_no_a_terceros(self):
        self.contrato.origen = "chat"
        self.contrato.estado = "completado"
        self.contrato.conversacion_id = "conversacion-demo"
        self.contrato.propuesta_id = "propuesta-aceptada"
        self.contrato.informe = {
            "fecha_aceptacion": "2026-12-01T10:00:00+00:00",
            "fecha_confirmacion_cliente": "2026-12-02T10:00:00+00:00",
            "fecha_confirmacion_especialista": "2026-12-02T11:00:00+00:00",
            "fecha_finalizacion": "2026-12-02T11:00:00+00:00",
            "negociacion": [],
        }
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
                "contratos.contrato_rutas.generar_pdf_recibo",
                return_value=b"%PDF-1.4\n",
            ),
        ):
            especialista = self.cliente.get(
                "/api/me/contratos/501/recibo"
            )
            with self.cliente.session_transaction() as sesion:
                sesion["cuenta_id"] = 17
            cliente = self.cliente.get("/api/me/contratos/501/recibo")
            with self.cliente.session_transaction() as sesion:
                sesion["cuenta_id"] = 19
            tercero = self.cliente.get("/api/me/contratos/501/recibo")

        self.assertEqual(especialista.status_code, 200)
        self.assertEqual(cliente.status_code, 200)
        self.assertEqual(especialista.mimetype, "application/pdf")
        self.assertEqual(tercero.status_code, 403)

    def test_no_se_descarga_recibo_antes_de_completar_el_servicio(self):
        with self.cliente.session_transaction() as sesion:
            sesion["cuenta_id"] = 17
        with patch(
            "contratos.contrato_rutas.fn_consultar_contrato",
            return_value=self.contrato,
        ):
            respuesta = self.cliente.get("/api/me/contratos/501/recibo")

        self.assertEqual(respuesta.status_code, 409)

    def test_servicio_chat_pendiente_no_permite_descargar_pdf(self):
        self.contrato.origen = "chat"
        self.contrato.conversacion_id = "conversacion-demo"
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
