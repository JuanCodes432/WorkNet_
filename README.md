# WorkNet

Demo universitaria para conectar clientes con especialistas. El sitio y todas
las APIs se ejecutan en un solo servidor Flask y comparten el origen
`http://127.0.0.1:5000/`.

## Instalaci?n y arranque

Desde la ra?z del repositorio:

```powershell
python -m pip install -r requirements.txt
python pypi.py
```

Inicia el servidor desde la ra?z del repositorio:

```powershell
python pypi.py
```

Abre <http://127.0.0.1:5000/> para iniciar. La API y las páginas deben usar el
mismo servidor Flask; no uses Live Server. La ruta de inicio `/` abre
`Pagina_Principal/Pagina_Principal.html`. Las resenas se consultan desde el
perfil de cada especialista. Tambien puedes abrir Crear perfil en
<http://127.0.0.1:5000/Perfil%20Profesional/Crear_Perfil.html> o iniciar sesi?n
en <http://127.0.0.1:5000/Perfil%20Profesional/Iniciar_Sesion.html>.

El servidor usa `WORKNET_HOST` para elegir la direcci?n donde escucha. En
producci?n configura `WORKNET_SECRET_KEY` con un valor secreto y
`WORKNET_COOKIE_SECURE=1` al servir mediante HTTPS. El valor secreto por
defecto solo es para desarrollo local.

## Datos

`data/` contiene los JSON persistidos: `contratos.json`, `resenas.json`,
`cuentas.json`, `contadores.json` y `mensajes.json`. Se crean al usarse si todavía no existen;
los cambios se escriben de forma segura para conservarlos entre reinicios. Las
contrase?as se guardan como hashes. Los archivos de datos locales se ignoran
en Git. `data/especialistas.json` contiene perfiles de demostración para las
búsquedas de especialistas.

Las cuentas pueden ser de cliente o especialista. El cliente no necesita
profesión ni estudios; el especialista solo debe indicar su profesión y puede
dejar vacía la formación académica. Los servicios nuevos se negocian en
Mensajes: el cliente escribe primero, el especialista envía una propuesta con
servicio, alcance, precio, fecha, lugar y condiciones, y el cliente puede
aceptarla o contraofertar. Al aceptar la última propuesta se crea un servicio
pendiente; solo el especialista puede completarlo.

La creacion de cuentas acepta `multipart/form-data`: el campo `profile`
contiene el perfil en JSON y `photo` es opcional (JPG, PNG o WebP, hasta 5 MB).
Las fotos se guardan en `data/profile_photos/` y se excluyen de Git.

Al arrancar, los datos de ejemplo se cargan únicamente cuando sus archivos
correspondientes están vacíos.

### Cuentas de demostración

Desde la raíz del repositorio, ejecuta `python py\cargar_demo.py` para crear o
actualizar cuatro cuentas demo: una pareja con ocho reseñas y dos servicios
acordados en el chat (uno pendiente y otro completado con informe HTML), y una
pareja interactiva con una conversación lista para negociar. La segunda
ejecución es idempotente y no duplica cuentas, servicios, propuestas, informes
ni reseñas.

Usa `python py\cargar_demo.py --reiniciar` para retirar y volver a crear los
datos demo. Se eliminan las tres conversaciones identificadas como creadas por
el cargador y sus mensajes y propuestas; sus servicios chat quedan retirados y
sin informe. También se retiran las ocho reseñas y las cuatro cuentas demo. Los
demás chats, contratos, cuentas y reseñas se conservan. Al crear cuentas o
reiniciar, el script solicita las contraseñas en una terminal interactiva, las
oculta al escribirlas y no las imprime.

Estas cuentas, sus conversaciones, servicios y reseñas son únicamente de
demostración y no representan personas ni servicios reales. La pareja
interactiva está vinculada a cuentas de demostración, no a usuarios externos.

### Pruebas manuales del flujo de servicios

1. Inicia sesión con el cliente y especialista de la pareja interactiva en dos
   ventanas. Abre Mensajes: el chat de demostración ya incluye el primer
   mensaje del cliente.
2. Como especialista, envía una propuesta con todos sus términos; como cliente,
   acéptala o contraoferta. Comprueba que solo se pueda responder a la propuesta
   vigente y que la negociación aparezca en el hilo.
3. Comprueba que el servicio aparezca como pendiente en ambos historiales y que
   solo el especialista pueda marcarlo como completado. Intenta completarlo con
   la cuenta cliente y consultar el informe con una tercera cuenta; ambas
   acciones deben rechazarse.
4. Completa el servicio con la confirmación y descarga el informe desde ambas
   cuentas. Verifica los términos acordados, las fechas, el historial de
   negociación y la nota de que no acredita pago ni reemplaza una factura.
   Reinicia el servidor, vuelve a iniciar sesión y comprueba que las
   conversaciones, los servicios y los informes persistan.
5. Como cliente, publica una reseña del servicio completado. Confirma que no se
   pueda reseñar un servicio pendiente ni publicar otra reseña para el mismo
   servicio, y revisa el resumen público.
6. Ejecuta `python -m unittest` desde `py\`. Ejecuta dos veces
   `python py\cargar_demo.py` y comprueba que sigan existiendo ocho reseñas con
   promedio 4,5, dos servicios de chat demo y una conversación interactiva.
   Finalmente prueba
   `python py\cargar_demo.py --reiniciar` y confirma que se regeneren los datos
   demo sin retirar otros datos.

## Rutas web

Los archivos de páginas están en `html/`, las hojas de estilo en `css/` y los
scripts JavaScript en `js/`. Las secciones de perfil y cuenta eliminada están
agrupadas en subcarpetas con el mismo nombre en cada tipo de archivo.

- `GET /`: redirige a la página principal `Pagina_Principal/Pagina_Principal.html`.
- `GET /Pagina_Principal/<archivo>`: sirve la página principal y sus recursos.
- `GET /resenas`: abre reseñas para un especialista o redirige al perfil si no se indica uno.
- `GET /Perfil%20Profesional/Perfil_Profesional.html`: perfil profesional y
  p?ginas est?ticas de esa carpeta.
- `GET /Perfil%20Profesional/Crear_Perfil.html`: crear perfil y cuenta.
- `GET /Perfil%20Profesional/Iniciar_Sesion.html`: inicio de sesi?n.
- `GET /contrato`: redirige al historial de servicios.
- `GET /historial-contratos`: redirige al historial de servicios.
- `GET /historial-servicios`: historial de servicios de la cuenta activa.
- `GET /Cuenta%20Eliminada/cuenta_eliminada.html`: confirmaci?n de cuenta
  eliminada.

## API

### Mensajes (`py/mensajes.py`, `py/api_mensajes.py`)

- `GET /api/mensajes`: consulta las conversaciones de la sesión activa.
- `POST /api/mensajes/iniciar` con `especialista_id`: crea o recupera un chat
  compartido entre el cliente y la cuenta profesional.
- `POST /api/mensajes`: envía un mensaje con `conversacion_id` y `texto`.
- `POST /api/mensajes/<conversacion_id>/propuestas`: el especialista envía una
  propuesta con los términos del servicio.
- `POST /api/mensajes/<conversacion_id>/propuestas/<propuesta_id>/contraoferta`:
  el cliente responde a la propuesta vigente con precio o condiciones y un
  mensaje.
- `POST /api/mensajes/<conversacion_id>/propuestas/<propuesta_id>/aceptar`:
  la parte correspondiente acepta la última propuesta y crea el servicio
  pendiente. Las propuestas anteriores quedan en el hilo como reemplazadas.
- `DELETE /api/mensajes/<id>`: elimina para todos un mensaje enviado por la cuenta activa.
  Los perfiles de demostración sin cuenta permiten probar el chat, pero los
  mensajes solo se guardan en la cuenta que los envía; no llegan a una persona
  real ni habilitan negociación o contratación.

### Especialistas (`py/match_perfiles.py`)

- `GET /api/especialistas`: lista los perfiles disponibles.
- `GET /api/especialistas/match?q=<solicitud>`: ordena los perfiles segun la
  solicitud escrita en el buscador de inicio.
- `GET /api/especialistas/<id>/perfil`: consulta el perfil profesional público
  que se abre desde cada resultado de búsqueda.

### Contratos (`py/contratos/contrato_rutas.py`)

- `POST /api/contratos`: rechaza la creación de contratos sueltos; los servicios
  nuevos solo se crean al aceptar una propuesta en el chat.
- `GET /api/me/contratos`: consulta los servicios de la cuenta activa.
- `GET /api/me/contratos/<id>/recibo`: descarga la constancia PDF del servicio
  anterior cuando está completado; solo el cliente puede descargarla.
- `PATCH /api/me/contratos/<id>`: solo el especialista puede marcar como
  completado un servicio chat pendiente. Al completarlo se guarda el informe.
- `GET /api/me/contratos/<id>/informe`: descarga el informe HTML del servicio
  completado; solo el cliente y el especialista participantes pueden acceder.
- `GET`, `PATCH`, `DELETE /api/contratos/<id>`

Las propuestas usan los estados `enviada`, `contraoferta`, `aceptada` y
`reemplazada`; solo se puede responder a la última. El especialista propone y
acepta contraofertas; el cliente acepta propuestas o contraoferta. Los servicios
del chat tienen estado `pendiente` o `completado`, y sus términos quedan
congelados al aceptar. El informe contiene las partes, el alcance, el precio,
las fechas y el resumen de propuestas; solo pueden descargarlo los dos
participantes. No acredita pago ni reemplaza una factura.

### Reseñas (`py/resenas/resena_rutas.py`)

- `GET /api/resenas?especialista_id=<id>`
- `GET /api/resenas?especialista=<nombre>`
- `POST /api/resenas`
- `PATCH`, `DELETE /api/resenas/<id>`

### Cuentas (`py/cuentas/cuenta_rutas.py`)

- `POST /api/accounts`: crea una cuenta de cliente o especialista e inicia sesi?n.
- `POST /api/sessions`: inicia sesi?n.
- `DELETE /api/me/session`: cierra sesi?n.
- `GET`, `PATCH /api/me/profile`: consulta o actualiza el perfil.
- `DELETE /api/me/account`: elimina la cuenta.
- `GET /api/cities`: consulta ciudades disponibles.

Las rutas POST y PATCH reciben un objeto JSON, excepto la creacion de cuenta
cuando se envia una foto. Las sesiones usan una cookie firmada HttpOnly con
duraci?n de siete d?as.
