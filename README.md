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
Mensajes: el cliente escribe primero y el especialista envía una propuesta con
servicio, alcance, precio, fecha, lugar y condiciones. El cliente puede
aceptarla o contraofertar. Cada aceptación crea un servicio independiente;
después de una aceptación puede iniciarse otra negociación en la misma
conversación, desde la ronda 1. Las propuestas previas permanecen en el
historial.

El servicio queda pendiente hasta que cliente y especialista confirmen su
finalización, una vez cada uno. La primera confirmación no cambia el estado y
el historial indica quién falta. Cuando confirma la segunda parte, el servicio
pasa a completado y sus términos quedan congelados. Ambos participantes pueden
descargar el recibo PDF; el informe HTML se conserva como descarga adicional.

La creacion de cuentas acepta `multipart/form-data`: el campo `profile`
contiene el perfil en JSON y `photo` es opcional (JPG, PNG o WebP, hasta 5 MB).
Las fotos se guardan en `data/profile_photos/` y se excluyen de Git.

Al arrancar, los datos de ejemplo se cargan únicamente cuando sus archivos
correspondientes están vacíos.

### Cuentas de demostración

Desde la raíz del repositorio, ejecuta `python py\cargar_demo.py` para crear o
actualizar cuatro cuentas demo: una pareja con ocho reseñas y dos servicios
acordados en el chat (uno pendiente, con una confirmación del especialista y
esperando al cliente, y otro completado con recibo PDF disponible), y una
pareja interactiva con una conversación lista para negociar. La segunda
ejecución es idempotente y no duplica cuentas, servicios, propuestas,
confirmaciones, informes ni reseñas.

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

1. Ejecuta `python py\cargar_demo.py` desde una terminal interactiva y asigna
   contraseñas a las cuentas demo. Inicia sesión con el cliente y el
   especialista de la pareja que tiene servicios en dos ventanas distintas. En
   el historial, comprueba que un servicio esté pendiente con una confirmación
   del especialista y esperando al cliente, y que el otro esté completado con
   recibo PDF disponible.
2. Desde el servicio completado, pulsa «Contratar de nuevo» para abrir el chat
   con ese especialista. El especialista envía una propuesta y el cliente la
   acepta. Comprueba que se cree un servicio pendiente independiente y que el
   servicio completado no cambie.
3. En esa conversación, envía otra propuesta. Comprueba que la nueva
   negociación empiece en ronda 1, que la anterior siga aceptada y que los
   servicios sean independientes.
4. En una de las nuevas contrataciones, sin confirmaciones previas, confirma la
   finalización desde una ventana. Comprueba que aún diga Pendiente y que
   indique quién falta. Confirma desde la otra ventana y verifica que pase a
   Completado. Intenta confirmar otra vez: la API debe responder 409.
5. Descarga el recibo PDF del servicio completado con ambas cuentas. Comprueba
   que una cuenta ajena reciba 403 y que solicitar el recibo de un servicio
   pendiente reciba 409. El PDF debe incluir el acuerdo, la negociación, las
   dos confirmaciones y la nota de que no acredita pago ni reemplaza una
   factura.
6. Como cliente, publica una reseña del servicio completado. Comprueba que un
   servicio pendiente no admita reseña. Reinicia el servidor, vuelve a iniciar
   sesión y verifica que conversaciones, servicios, confirmaciones y recibos
   persistan.
7. Ejecuta `python -m unittest` desde `py\`. Ejecuta dos veces
   `python py\cargar_demo.py` y comprueba que no se dupliquen las ocho reseñas,
   los dos servicios chat, las confirmaciones ni la conversación interactiva.
   Finalmente ejecuta `python py\cargar_demo.py --reiniciar` y confirma que se
   regeneren los datos demo sin retirar otros datos.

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
  propuesta con los términos del servicio. Después de aceptar una propuesta
  puede iniciar una negociación nueva en esa conversación; cada ciclo empieza
  en ronda 1.
- `POST /api/mensajes/<conversacion_id>/propuestas/<propuesta_id>/contraoferta`:
  el cliente responde a la propuesta vigente con precio o condiciones y un
  mensaje.
- `POST /api/mensajes/<conversacion_id>/propuestas/<propuesta_id>/aceptar`:
  la parte correspondiente acepta la propuesta vigente y crea un servicio
  independiente en estado pendiente. La negociación aceptada permanece en el
  historial; los servicios anteriores no se modifican.
- `DELETE /api/mensajes/<id>`: elimina para todos un mensaje enviado por la
  cuenta activa; los eventos de confirmación no se pueden eliminar.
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
  completado. En servicios chat, solo pueden descargarlo el cliente y el
  especialista participantes; responde 409 si sigue pendiente y 403 para
  cualquier otra cuenta.
- `POST /api/me/contratos/<id>/confirmar-finalizacion`: registra una
  confirmación del cliente o del especialista. Solo se puede confirmar una vez
  por participante; el servicio sigue pendiente hasta la segunda confirmación.
  Una repetición o un servicio aún incompleto responde 409, una cuenta ajena
  responde 403 y una sesión ausente responde 401.
- `PATCH /api/me/contratos/<id>`: conserva las acciones de servicios anteriores;
  no permite completar un servicio chat saltándose la confirmación doble.
- `GET /api/me/contratos/<id>/informe`: descarga el informe HTML del servicio
  completado; solo el cliente y el especialista participantes pueden acceder.
- `GET`, `PATCH`, `DELETE /api/contratos/<id>`

Las propuestas usan los estados `enviada`, `contraoferta`, `aceptada` y
`reemplazada`; solo se puede responder a la propuesta vigente. El especialista
propone y acepta contraofertas; el cliente acepta propuestas o contraofertas.
Los servicios del chat permanecen `pendiente` hasta que ambas partes confirman
la finalización; entonces pasan a `completado` y sus términos quedan congelados.
El informe HTML contiene las partes, el alcance, el precio, las fechas y el
resumen de propuestas. El recibo PDF incluye además ambas confirmaciones y solo
está disponible para los dos participantes cuando el servicio está completado.
Ninguno de los documentos acredita pago ni reemplaza una factura.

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
