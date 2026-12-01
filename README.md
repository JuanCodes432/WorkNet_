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
profesi?n ni estudios; el especialista solo debe indicar su profesi?n y puede
dejar vac?a la formaci?n acad?mica. Para contratar, inicia el chat, acuerda un
precio y env?a la solicitud; el especialista agrega la descripci?n, acepta y
puede marcar el servicio como completado desde su historial.

La creacion de cuentas acepta `multipart/form-data`: el campo `profile`
contiene el perfil en JSON y `photo` es opcional (JPG, PNG o WebP, hasta 5 MB).
Las fotos se guardan en `data/profile_photos/` y se excluyen de Git.

Al arrancar, los contratos y las seis rese?as de ejemplo de Carlos G?mez se
cargan ?nicamente cuando sus archivos correspondientes est?n vac?os.

### Cuentas de demostración

Desde la raíz del repositorio, ejecuta `python py\cargar_demo.py` para crear o actualizar las dos cuentas de demostración y sus datos asociados. Usa `python py\cargar_demo.py --reiniciar` para eliminarlos y volverlos a crear. El script solicita las contraseñas en una terminal interactiva y las oculta al escribirlas.

Estas cuentas, sus contratos y sus reseñas son únicamente de demostración y no representan servicios reales.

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
- `POST /api/mensajes/<conversacion_id>/precio`: propone un precio (`accion:
  proponer`) o acepta el precio pendiente (`accion: aceptar`). El contrato solo
  se puede crear después de aceptar una propuesta.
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

- `POST /api/me/contratos`: crea una solicitud con el precio previamente
  acordado en el chat.
- `GET /api/me/contratos`: consulta los servicios de la cuenta activa.
- `GET /api/me/contratos/<id>/recibo`: descarga la constancia PDF del servicio
  cuando está completado; solo el cliente del contrato puede descargarla.
- `PATCH /api/me/contratos/<id>`: el especialista completa la descripción,
  acepta la solicitud y marca el servicio como finalizado.
- `GET`, `PATCH`, `DELETE /api/contratos/<id>`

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
