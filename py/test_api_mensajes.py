import copy
import unittest
from unittest.mock import patch

from api import create_app


class ApiMensajesTests(unittest.TestCase):
    def setUp(self):
        self.registros = []
        self.archivos = {"mensajes": [], "contratos": [], "contadores": {}}
        self.proximo_id = 500
        self.cargar_patch = patch(
            "mensajes.almacenamiento.cargar",
            side_effect=self.cargar,
        )
        self.guardar_patch = patch(
            "mensajes.almacenamiento.guardar",
            side_effect=self.guardar,
        )
        self.siguiente_id_patch = patch(
            "mensajes.almacenamiento.siguiente_id",
            side_effect=self.siguiente_id,
        )
        self.cargar_patch.start()
        self.guardar_patch.start()
        self.siguiente_id_patch.start()
        self.addCleanup(self.cargar_patch.stop)
        self.addCleanup(self.guardar_patch.stop)
        self.addCleanup(self.siguiente_id_patch.stop)

        app = create_app()
        app.config["TESTING"] = True
        self.cliente = app.test_client()
        with self.cliente.session_transaction() as sesion:
            sesion["cuenta_id"] = 17

    def cargar(self, nombre):
        return copy.deepcopy(self.archivos[nombre])

    def guardar(self, nombre, registros):
        self.archivos[nombre] = copy.deepcopy(registros)
        if nombre == "mensajes":
            self.registros[:] = copy.deepcopy(registros)

    def siguiente_id(self, nombre):
        self.proximo_id += 1
        return self.proximo_id

    def nueva_conversacion(self):
        with (
            patch(
                "mensajes.buscar_especialista",
                return_value={
                    "id": 41,
                    "nombre": "Ana Martínez",
                    "profesion": "Electricista",
                    "ciudad": "Cali, Valle del Cauca",
                    "foto": "/profile-photos/ana.png",
                    "_cuenta_id": 18,
                },
            ),
            patch(
                "mensajes.fn_obtener_perfil",
                return_value={
                    "name": "Luis Pérez",
                    "city": "Popayán, Cauca",
                    "photoUrl": "/profile-photos/luis.png",
                    "accountType": "client",
                },
            ),
        ):
            respuesta = self.cliente.post(
                "/api/mensajes/iniciar",
                json={"especialista_id": 41},
            )
        self.assertEqual(respuesta.status_code, 201)
        return respuesta.get_json()

    def test_usuario_sin_sesion_no_puede_consultar_mensajes(self):
        respuesta = self.cliente.application.test_client().get("/api/mensajes")

        self.assertEqual(respuesta.status_code, 401)

    def test_perfil_de_demo_permite_enviar_mensajes_sin_receptor_real(self):
        with (
            patch(
                "mensajes.buscar_especialista",
                return_value={
                    "id": 41,
                    "nombre": "Ana Martínez",
                    "profesion": "Electricista",
                    "ciudad": "Cali, Valle del Cauca",
                },
            ),
            patch(
                "mensajes.fn_obtener_perfil",
                return_value={
                    "name": "Luis Pérez",
                    "city": "Popayán",
                    "accountType": "client",
                },
            ),
        ):
            respuesta = self.cliente.post(
                "/api/mensajes/iniciar",
                json={"especialista_id": 41},
            )

        self.assertEqual(respuesta.status_code, 201)
        conversacion = respuesta.get_json()
        self.assertTrue(conversacion["es_demo"])
        self.assertFalse(conversacion["puede_proponer_precio"])
        self.assertEqual(self.registros[0]["participantes"], [17])

        enviado = self.cliente.post(
            "/api/mensajes",
            json={
                "conversacion_id": conversacion["id"],
                "texto": "Hola, quisiera consultar por el servicio.",
            },
        )

        self.assertEqual(enviado.status_code, 201)
        guardadas = self.cliente.get("/api/mensajes").get_json()
        self.assertEqual(len(guardadas), 1)
        self.assertTrue(guardadas[0]["es_demo"])
        self.assertEqual(
            guardadas[0]["mensajes"][0]["texto"],
            "Hola, quisiera consultar por el servicio.",
        )

    def test_chat_compartido_persiste_mensajes_entre_cuentas(self):
        conversacion = self.nueva_conversacion()
        creado = self.cliente.post(
            "/api/mensajes",
            json={
                "conversacion_id": conversacion["id"],
                "texto": "¿Cuánto cuesta instalar el servicio?",
            },
        )
        self.assertEqual(creado.status_code, 201)

        otro_cliente = self.cliente.application.test_client()
        with otro_cliente.session_transaction() as sesion:
            sesion["cuenta_id"] = 18
        self.registros[0].pop("cliente_foto")
        with patch(
            "mensajes.fn_obtener_perfil",
            return_value={"photoUrl": "/profile-photos/luis-actualizada.png"},
        ):
            recibidos = otro_cliente.get("/api/mensajes").get_json()

        self.assertEqual(len(recibidos), 1)
        self.assertEqual(recibidos[0]["nombre"], "Luis Pérez")
        self.assertEqual(
            recibidos[0]["foto"],
            "/profile-photos/luis-actualizada.png",
        )
        self.assertEqual(recibidos[0]["mensajes"][0]["de"], "otro")
        self.assertEqual(
            recibidos[0]["mensajes"][0]["texto"],
            "¿Cuánto cuesta instalar el servicio?",
        )

        respuesta = otro_cliente.post(
            "/api/mensajes",
            json={
                "conversacion_id": conversacion["id"],
                "texto": "El servicio cuesta 80000 pesos.",
            },
        )
        self.assertEqual(respuesta.status_code, 201)
        enviados = self.cliente.get("/api/mensajes").get_json()
        self.assertEqual(enviados[0]["mensajes"][-1]["de"], "otro")

    def _enviar_mensaje_cliente(self, conversacion):
        return self.cliente.post(
            "/api/mensajes",
            json={
                "conversacion_id": conversacion["id"],
                "texto": "Quisiera conocer el alcance y la disponibilidad.",
            },
        )

    def _iniciar_como_especialista(self):
        especialista = self.cliente.application.test_client()
        with especialista.session_transaction() as sesion:
            sesion["cuenta_id"] = 18
        return especialista

    def _datos_propuesta(self):
        return {
            "servicio": "Instalación eléctrica",
            "alcance": "Instalación de luminarias y revisión del circuito.",
            "precio": 80000,
            "fecha": "2026-12-01",
            "lugar": "Popayán, Cauca",
            "condiciones": "Materiales incluidos.",
        }

    def test_el_cliente_acepta_propuesta_y_se_crea_un_servicio_pendiente(self):
        conversacion = self.nueva_conversacion()
        self.assertEqual(self._enviar_mensaje_cliente(conversacion).status_code, 201)
        especialista = self._iniciar_como_especialista()
        propuesta = especialista.post(
            f"/api/mensajes/{conversacion['id']}/propuestas",
            json=self._datos_propuesta(),
        )
        self.assertEqual(propuesta.status_code, 201)
        propuesta_id = propuesta.get_json()["propuesta_actual"]["id"]
        self.assertEqual(
            propuesta.get_json()["propuesta_actual"]["estado"],
            "enviada",
        )

        no_puede_aceptar = especialista.post(
            f"/api/mensajes/{conversacion['id']}/propuestas/"
            f"{propuesta_id}/aceptar",
        )
        aceptado = self.cliente.post(
            f"/api/mensajes/{conversacion['id']}/propuestas/"
            f"{propuesta_id}/aceptar",
        )
        duplicado = self.cliente.post(
            f"/api/mensajes/{conversacion['id']}/propuestas/"
            f"{propuesta_id}/aceptar",
        )

        self.assertEqual(no_puede_aceptar.status_code, 403)
        self.assertEqual(aceptado.status_code, 201)
        self.assertEqual(aceptado.get_json()["servicio"]["estado"], "pendiente")
        self.assertEqual(aceptado.get_json()["servicio"]["origen"], "chat")
        self.assertEqual(aceptado.get_json()["servicio"]["propuesta_id"], propuesta_id)
        self.assertEqual(len(self.archivos["contratos"]), 1)
        self.assertEqual(duplicado.status_code, 409)

    def test_puede_recontratar_a_la_misma_persona_en_ciclos_independientes(self):
        conversacion = self.nueva_conversacion()
        self._enviar_mensaje_cliente(conversacion)
        especialista = self._iniciar_como_especialista()
        servicios = []
        propuestas = []

        for numero in range(3):
            respuesta = especialista.post(
                f"/api/mensajes/{conversacion['id']}/propuestas",
                json={
                    **self._datos_propuesta(),
                    "servicio": f"Servicio independiente {numero + 1}",
                    "precio": 80000 + numero * 1000,
                },
            )
            self.assertEqual(respuesta.status_code, 201)
            actualizada = respuesta.get_json()
            propuesta = actualizada["propuesta_actual"]
            propuestas.append(propuesta)
            aceptacion = self.cliente.post(
                f"/api/mensajes/{conversacion['id']}/propuestas/"
                f"{propuesta['id']}/aceptar",
            )
            self.assertEqual(aceptacion.status_code, 201)
            servicios.append(aceptacion.get_json()["servicio"])

        self.assertEqual([item["ronda"] for item in propuestas], [1, 1, 1])
        self.assertEqual(
            len({item["negociacion_id"] for item in propuestas}),
            3,
        )
        self.assertEqual(len({item["id"] for item in servicios}), 3)
        self.assertEqual(len(self.archivos["contratos"]), 3)
        self.assertEqual(
            [item["estado"] for item in self.archivos["contratos"]],
            ["pendiente", "pendiente", "pendiente"],
        )
        self.assertEqual(
            [item["propuesta_id"] for item in self.archivos["contratos"]],
            [item["id"] for item in propuestas],
        )
        historial = self.cliente.get("/api/mensajes").get_json()[0][
            "propuestas"
        ]
        estados_por_id = {
            item["id"]: item["estado"]
            for item in historial
        }
        self.assertTrue(all(
            estados_por_id[item["id"]] == "aceptada"
            for item in propuestas
        ))

    def test_el_especialista_puede_aceptar_la_contraoferta_vigente(self):
        conversacion = self.nueva_conversacion()
        self._enviar_mensaje_cliente(conversacion)
        especialista = self._iniciar_como_especialista()
        propuesta = especialista.post(
            f"/api/mensajes/{conversacion['id']}/propuestas",
            json=self._datos_propuesta(),
        ).get_json()["propuesta_actual"]
        contraoferta = self.cliente.post(
            f"/api/mensajes/{conversacion['id']}/propuestas/"
            f"{propuesta['id']}/contraoferta",
            json={
                "precio": 75000,
                "condiciones": "El cliente aporta las luminarias.",
                "mensaje": "¿Podemos ajustar el valor por los materiales?",
            },
        )

        self.assertEqual(contraoferta.status_code, 201)
        propuesta_reemplazada = next(
            item
            for item in contraoferta.get_json()["propuestas"]
            if item["id"] == propuesta["id"]
        )
        self.assertEqual(propuesta_reemplazada["estado"], "reemplazada")
        vigente = contraoferta.get_json()["propuesta_actual"]
        aceptado_por_cliente = self.cliente.post(
            f"/api/mensajes/{conversacion['id']}/propuestas/"
            f"{vigente['id']}/aceptar",
        )
        aceptado_por_especialista = especialista.post(
            f"/api/mensajes/{conversacion['id']}/propuestas/"
            f"{vigente['id']}/aceptar",
        )

        self.assertEqual(aceptado_por_cliente.status_code, 403)
        self.assertEqual(aceptado_por_especialista.status_code, 201)
        self.assertEqual(
            aceptado_por_especialista.get_json()["servicio"]["precio"],
            75000,
        )

    def test_solo_la_ultima_propuesta_puede_aceptarse(self):
        conversacion = self.nueva_conversacion()
        self._enviar_mensaje_cliente(conversacion)
        especialista = self._iniciar_como_especialista()
        propuesta_inicial = especialista.post(
            f"/api/mensajes/{conversacion['id']}/propuestas",
            json=self._datos_propuesta(),
        ).get_json()["propuesta_actual"]
        contraoferta = self.cliente.post(
            f"/api/mensajes/{conversacion['id']}/propuestas/"
            f"{propuesta_inicial['id']}/contraoferta",
            json={
                "precio": 75000,
                "mensaje": "Propongo ajustar el precio.",
            },
        ).get_json()["propuesta_actual"]
        propuesta_nueva = especialista.post(
            f"/api/mensajes/{conversacion['id']}/propuestas",
            json={**self._datos_propuesta(), "precio": 77000},
        ).get_json()

        contraoferta_reemplazada = next(
            item
            for item in propuesta_nueva["propuestas"]
            if item["id"] == contraoferta["id"]
        )
        aceptar_anterior = self.cliente.post(
            f"/api/mensajes/{conversacion['id']}/propuestas/"
            f"{contraoferta['id']}/aceptar",
        )
        aceptar_actual = self.cliente.post(
            f"/api/mensajes/{conversacion['id']}/propuestas/"
            f"{propuesta_nueva['propuesta_actual']['id']}/aceptar",
        )

        self.assertEqual(contraoferta_reemplazada["estado"], "reemplazada")
        self.assertEqual(aceptar_anterior.status_code, 409)
        self.assertEqual(aceptar_actual.status_code, 201)
        self.assertEqual(aceptar_actual.get_json()["servicio"]["precio"], 77000)

    def test_propuesta_exige_mensaje_cliente_y_datos_validos(self):
        conversacion = self.nueva_conversacion()
        especialista = self._iniciar_como_especialista()
        url = f"/api/mensajes/{conversacion['id']}/propuestas"
        sin_mensaje = especialista.post(url, json=self._datos_propuesta())
        self._enviar_mensaje_cliente(conversacion)
        precio_invalido = especialista.post(
            url,
            json={**self._datos_propuesta(), "precio": 0},
        )

        self.assertEqual(sin_mensaje.status_code, 409)
        self.assertEqual(precio_invalido.status_code, 400)

    def test_acciones_de_propuesta_respetan_sesion_y_participantes(self):
        conversacion = self.nueva_conversacion()
        url = f"/api/mensajes/{conversacion['id']}/propuestas"
        sin_sesion = self.cliente.application.test_client().post(
            url,
            json=self._datos_propuesta(),
        )
        cliente_no_especialista = self.cliente.post(
            url,
            json=self._datos_propuesta(),
        )
        otro_usuario = self.cliente.application.test_client()
        with otro_usuario.session_transaction() as sesion:
            sesion["cuenta_id"] = 19
        ajeno = otro_usuario.post(url, json=self._datos_propuesta())

        self.assertEqual(sin_sesion.status_code, 401)
        self.assertEqual(cliente_no_especialista.status_code, 403)
        self.assertEqual(ajeno.status_code, 403)

    def _crear_servicio_chat(self):
        conversacion = self.nueva_conversacion()
        self._enviar_mensaje_cliente(conversacion)
        especialista = self._iniciar_como_especialista()
        propuesta = especialista.post(
            f"/api/mensajes/{conversacion['id']}/propuestas",
            json=self._datos_propuesta(),
        ).get_json()["propuesta_actual"]
        aceptado = self.cliente.post(
            f"/api/mensajes/{conversacion['id']}/propuestas/"
            f"{propuesta['id']}/aceptar",
        )
        self.assertEqual(aceptado.status_code, 201)
        return conversacion, especialista, aceptado.get_json()["servicio"]

    def test_doble_confirmacion_en_ambos_ordenes_y_eventos_de_chat(self):
        conversacion, especialista, servicio = self._crear_servicio_chat()
        ruta = (
            f"/api/me/contratos/{servicio['id']}/confirmar-finalizacion"
        )

        with patch(
            "contratos.contrato_rutas.buscar_especialista",
            return_value={"_cuenta_id": 18},
        ):
            primero = especialista.post(ruta)
        self.assertEqual(primero.status_code, 200)
        self.assertEqual(primero.get_json()["estado"], "pendiente")
        self.assertIsNotNone(
            primero.get_json()["confirmacion_especialista_fecha"]
        )

        with patch(
            "contratos.contrato_rutas.buscar_especialista",
            return_value={"_cuenta_id": 18},
        ):
            duplicado = especialista.post(ruta)
        self.assertEqual(duplicado.status_code, 409)
        self.assertEqual(self.archivos["contratos"][0]["estado"], "pendiente")

        segundo = self.cliente.post(ruta)
        self.assertEqual(segundo.status_code, 200)
        datos_finales = segundo.get_json()
        self.assertEqual(datos_finales["estado"], "completado")
        self.assertIsNotNone(datos_finales["fecha_finalizacion"])
        self.assertIsNotNone(datos_finales["confirmacion_cliente_fecha"])
        self.assertIsNotNone(datos_finales["confirmacion_especialista_fecha"])
        self.assertEqual(
            datos_finales["informe"]["fecha_confirmacion_cliente"],
            datos_finales["confirmacion_cliente_fecha"],
        )
        self.assertEqual(
            datos_finales["informe"]["fecha_confirmacion_especialista"],
            datos_finales["confirmacion_especialista_fecha"],
        )
        with (
            patch(
                "contratos.contrato_rutas.buscar_especialista",
                return_value={"_cuenta_id": 18},
            ),
            patch(
                "contratos.contrato_historial.buscar_especialista",
                return_value={"_cuenta_id": 18},
            ),
        ):
            repetido_completado = especialista.post(ruta)
        self.assertEqual(repetido_completado.status_code, 409)
        eventos = self.cliente.get("/api/mensajes").get_json()[0]["mensajes"]
        confirmaciones = [
            item
            for item in eventos
            if item["tipo"] == "confirmacion_finalizacion"
        ]
        self.assertEqual(len(confirmaciones), 2)
        self.assertEqual(
            {item["servicio_id"] for item in confirmaciones},
            {servicio["id"]},
        )
        self.assertEqual(
            self.cliente.delete(
                f"/api/mensajes/{confirmaciones[1]['id']}"
            ).status_code,
            403,
        )

    def test_doble_confirmacion_en_orden_cliente_primero(self):
        _, especialista, servicio = self._crear_servicio_chat()
        ruta = (
            f"/api/me/contratos/{servicio['id']}/confirmar-finalizacion"
        )

        cliente_primero = self.cliente.post(ruta)
        self.assertEqual(cliente_primero.status_code, 200)
        self.assertEqual(cliente_primero.get_json()["estado"], "pendiente")
        with patch(
            "contratos.contrato_rutas.buscar_especialista",
            return_value={"_cuenta_id": 18},
        ):
            especialista_segundo = especialista.post(ruta)

        self.assertEqual(especialista_segundo.status_code, 200)
        self.assertEqual(especialista_segundo.get_json()["estado"], "completado")

    def test_confirmacion_de_usuario_ajeno_y_servicio_inexistente(self):
        _, _, servicio = self._crear_servicio_chat()
        ruta = (
            f"/api/me/contratos/{servicio['id']}/confirmar-finalizacion"
        )
        ajeno = self.cliente.application.test_client()
        with ajeno.session_transaction() as sesion:
            sesion["cuenta_id"] = 19
        sin_sesion = self.cliente.application.test_client()

        with patch(
            "contratos.contrato_rutas.buscar_especialista",
            return_value={"_cuenta_id": 18},
        ):
            respuesta_ajeno = ajeno.post(ruta)
        self.assertEqual(respuesta_ajeno.status_code, 403)
        self.assertEqual(sin_sesion.post(ruta).status_code, 401)
        self.assertEqual(
            self.cliente.post(
                "/api/me/contratos/999999/confirmar-finalizacion"
            ).status_code,
            404,
        )

    def test_ruta_de_precio_antigua_y_creacion_suelta_de_contrato_se_bloquean(self):
        conversacion = self.nueva_conversacion()
        precio_antiguo = self.cliente.post(
            f"/api/mensajes/{conversacion['id']}/precio",
            json={"accion": "proponer", "precio": 80000},
        )
        contrato_me = self.cliente.post(
            "/api/me/contratos",
            json={"servicio": "Instalación eléctrica", "precio": 80000},
        )
        contrato_api = self.cliente.post(
            "/api/contratos",
            json={"servicio": "Instalación eléctrica", "precio": 80000},
        )

        self.assertEqual(precio_antiguo.status_code, 409)
        self.assertEqual(contrato_me.status_code, 409)
        self.assertEqual(contrato_api.status_code, 409)
        self.assertEqual(self.archivos["contratos"], [])

    def test_no_permite_eliminar_mensaje_de_otra_cuenta(self):
        conversacion = self.nueva_conversacion()
        creado = self.cliente.post(
            "/api/mensajes",
            json={
                "conversacion_id": conversacion["id"],
                "texto": "Mensaje del cliente.",
            },
        )
        mensaje_id = creado.get_json()["id"]
        otro_cliente = self.cliente.application.test_client()
        with otro_cliente.session_transaction() as sesion:
            sesion["cuenta_id"] = 18

        respuesta = otro_cliente.delete(f"/api/mensajes/{mensaje_id}")

        self.assertEqual(respuesta.status_code, 403)


if __name__ == "__main__":
    unittest.main()
