
let ESPECIALISTA = "";
let ESPECIALISTA_ID = null;
let CLIENTE_ACTUAL = "";

let resenas = [];
let filtro = "todas";
let orden = "destacadas";
let expandido = false;
const marcadasUtiles = new Set();

const lista = document.getElementById("lista-resenas");
const contador = document.getElementById("contador");
const botonMas = document.getElementById("btn-mas");
const selectOrden = document.getElementById("orden");
const contenedorFiltros = document.getElementById("filtros");
const aviso = document.getElementById("aviso");
const botonMenu = document.getElementById("btn-menu");
const barraLateral = document.getElementById("sidebar");
const fondoMenu = document.getElementById("fondo-menu");
const formularioResena = document.getElementById("form-resena");
const mensajeFormulario = document.getElementById("mensaje-form-resena");
const selectorContrato = formularioResena.elements.contrato_id;
const usaCascara = document.body.dataset.worknetShell === "reviews";
const promedioResenas = document.getElementById("promedio-resenas");
const promedioDetalle = document.getElementById("promedio-detalle");
const estrellasResumen = document.getElementById("estrellas-resumen");
const totalResenas = document.getElementById("total-resenas");
const promedioPerfil = document.getElementById("promedio-perfil");
const estrellasPerfil = document.getElementById("estrellas-perfil");
const totalPerfil = document.getElementById("total-perfil");
const botonEnviarMensaje = document.getElementById("btn-enviar-mensaje");
let especialistaIdChat = null;

function escaparHtml(valor) {
  return String(valor).replace(/[&<>"']/g, (caracter) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;"
  })[caracter]);
}

function dibujarEstrellas(valoracion) {
  const cantidad = Math.max(0, Math.min(5, Math.round(valoracion)));
  let html = "";
  for (let i = 0; i < cantidad; i++) html += "<span>★</span>";
  for (let i = cantidad; i < 5; i++) {
    html += '<span class="star-empty">★</span>';
  }
  return `<span class="stars" aria-label="${cantidad} de 5 estrellas">${html}</span>`;
}

function textoResenas(cantidad) {
  return `${cantidad} ${cantidad === 1 ? "reseña" : "reseñas"}`;
}

function dibujarAvatar(foto, nombre) {
  if (foto) {
    return `<img class="avatar-photo" src="${escaparHtml(foto)}" alt="">`;
  }
  const iniciales = nombre
    .split(/\s+/)
    .map((parte) => parte[0] || "")
    .slice(0, 2)
    .join("")
    .toUpperCase();
  return `<span class="avatar-fallback" aria-hidden="true">${iniciales}</span>`;
}

function dibujarResena(resena) {
  const nombre = escaparHtml(resena.cliente);
  const comentario = escaparHtml(resena.comentario);
  const id = escaparHtml(resena.id);
  const esUtil = marcadasUtiles.has(resena.id);
  const accionesPropias = resena.cliente === CLIENTE_ACTUAL
    ? `
      <div class="review-actions">
        <button class="review-action" type="button" data-editar="${id}"
                aria-expanded="false">Editar</button>
        <button class="review-action delete" type="button" data-eliminar="${id}">
          Eliminar
        </button>
      </div>
      <form class="review-edit-form" data-form-edicion="${id}" hidden>
        <label>
          Calificación
          <select name="calificacion" required>
            <option value="5" ${resena.calificacion === 5 ? "selected" : ""}>5 estrellas</option>
            <option value="4" ${resena.calificacion === 4 ? "selected" : ""}>4 estrellas</option>
            <option value="3" ${resena.calificacion === 3 ? "selected" : ""}>3 estrellas</option>
            <option value="2" ${resena.calificacion === 2 ? "selected" : ""}>2 estrellas</option>
            <option value="1" ${resena.calificacion === 1 ? "selected" : ""}>1 estrella</option>
          </select>
        </label>
        <label>
          Comentario
          <textarea name="comentario" rows="3" maxlength="1000" required>${comentario}</textarea>
        </label>
        <div class="review-actions">
          <button class="review-action save" type="submit">Guardar cambios</button>
          <button class="review-action" type="button" data-cancelar="${id}">Cancelar</button>
        </div>
        <p class="review-form-message" role="status" aria-live="polite" hidden></p>
      </form>`
    : "";

  return `
    <article class="review-card">
      <div class="review-head">
        <div class="reviewer">
          ${dibujarAvatar(null, resena.cliente)}
          <div>
            <strong>${nombre}</strong>
            <span>Cliente de ${escaparHtml(ESPECIALISTA)}</span>
          </div>
        </div>
        <div class="rating-row">
          ${dibujarEstrellas(resena.calificacion)}
          <strong>${escaparHtml(resena.calificacion)}/5</strong>
        </div>
      </div>
      <p class="review-quote">${comentario}</p>
      <button class="helpful-button ${esUtil ? "selected" : ""}" type="button"
              aria-pressed="${esUtil}" data-util="${id}">
        ${esUtil ? "Te resulta útil" : "Me resulta útil"}
      </button>
      ${accionesPropias}
    </article>`;
}

function actualizarResumen() {
  const total = resenas.length;
  const promedio = total
    ? resenas.reduce((suma, resena) => suma + resena.calificacion, 0) / total
    : 0;
  const promedioTexto = promedio.toFixed(1);

  promedioResenas.textContent = promedioTexto;
  promedioDetalle.textContent = `${promedioTexto}/5`;
  estrellasResumen.innerHTML = dibujarEstrellas(promedio);
  estrellasResumen.setAttribute(
    "aria-label",
    `${promedioTexto} de 5 estrellas`
  );
  totalResenas.textContent = `Basado en ${textoResenas(total)}`;
  promedioPerfil.textContent = `${promedioTexto}/5`;
  estrellasPerfil.innerHTML = dibujarEstrellas(promedio);
  estrellasPerfil.setAttribute(
    "aria-label",
    `${promedioTexto} de 5 estrellas`
  );
  totalPerfil.textContent = `${textoResenas(total)} de clientes`;
}

function dibujarLista() {
  let resultado = filtro === "todas"
    ? [...resenas]
    : resenas.filter((resena) => resena.calificacion === Number(filtro));

  if (orden === "mayor") {
    resultado.sort((a, b) => b.calificacion - a.calificacion);
  }
  if (orden === "menor") {
    resultado.sort((a, b) => a.calificacion - b.calificacion);
  }

  const visibles = expandido ? resultado : resultado.slice(0, 3);
  lista.innerHTML = visibles.map(dibujarResena).join("");
  contador.textContent = `Mostrando ${visibles.length} de ${resultado.length} ${
    resultado.length === 1 ? "reseña" : "reseñas"
  }`;
  botonMas.textContent = "Mostrar más";
  botonMas.setAttribute("aria-label", "Mostrar más reseñas");
  botonMas.hidden = visibles.length >= resultado.length;
  actualizarResumen();
  lista.setAttribute("aria-busy", "false");

  if (resultado.length === 0) {
    lista.textContent = "Todavía no hay reseñas para este filtro.";
  }
}

function mostrarErrorLista(texto, accionReintentar = cargarResenas) {
  const mensaje = document.createElement("p");
  mensaje.className = "review-load-state";
  mensaje.setAttribute("role", "alert");
  mensaje.textContent = texto;
  const reintentar = document.createElement("button");
  reintentar.type = "button";
  reintentar.className = "wn-button wn-button--secondary";
  reintentar.textContent = "Reintentar";
  reintentar.addEventListener("click", accionReintentar);
  lista.replaceChildren(mensaje, reintentar);
  lista.setAttribute("aria-busy", "false");
}

async function cargarResenas() {
  lista.setAttribute("aria-busy", "true");
  lista.textContent = "Cargando reseñas...";
  try {
    const parametros = new URLSearchParams({
      especialista_id: String(ESPECIALISTA_ID)
    });
    const respuesta = await fetch(`/api/resenas?${parametros}`);
    const datos = await respuesta.json();
    if (!respuesta.ok) {
      throw new Error(datos.error || "No se pudieron cargar las reseñas.");
    }

    resenas = datos;
    dibujarLista();
  } catch (error) {
    console.error("No se pudieron cargar las reseñas:", error);
    mostrarErrorLista("No se pudieron cargar las reseñas.", cargarResenas);
    contador.textContent = "";
  }
}

async function cargarContratosDisponibles() {
  if (!CLIENTE_ACTUAL) return;
  mensajeFormulario.hidden = true;
  mensajeFormulario.replaceChildren();
  mensajeFormulario.classList.remove("error");
  mensajeFormulario.setAttribute("role", "status");
  try {
    const parametros = new URLSearchParams({
      especialista_id: String(ESPECIALISTA_ID)
    });
    const [respuestaContratos, respuestaResenas] = await Promise.all([
      fetch("/api/contratos"),
      fetch(`/api/resenas?${parametros}`)
    ]);
    const [contratos, resenasExistentes] = await Promise.all([
      respuestaContratos.json(),
      respuestaResenas.json()
    ]);
    if (!respuestaContratos.ok) {
      throw new Error(contratos.error || "No se pudieron cargar los contratos.");
    }
    if (!respuestaResenas.ok) {
      throw new Error(resenasExistentes.error || "No se pudieron consultar las reseñas.");
    }

    const contratosResenados = new Set(
      resenasExistentes.map((resena) => resena.contrato_id)
    );
    const disponibles = contratos.filter((contrato) => (
      contrato.estado === "activo"
      && contrato.especialista === ESPECIALISTA
      && contrato.cliente === CLIENTE_ACTUAL
      && !contratosResenados.has(contrato.id)
    ));

    selectorContrato.replaceChildren(
      new Option("Selecciona un contrato", ""),
      ...disponibles.map((contrato) => {
        const opcion = new Option(
          `#${contrato.id} · ${contrato.cliente} — ${contrato.servicio}`,
          contrato.id
        );
        return opcion;
      })
    );
    if (disponibles.length === 0) {
      mensajeFormulario.textContent = "No hay contratos disponibles para reseñar.";
      mensajeFormulario.classList.remove("error");
      mensajeFormulario.setAttribute("role", "status");
      mensajeFormulario.hidden = false;
    }
  } catch (error) {
    console.error("No se pudieron cargar los contratos disponibles:", error);
    mensajeFormulario.textContent = error.message;
    mensajeFormulario.classList.add("error");
    mensajeFormulario.setAttribute("role", "alert");
    mensajeFormulario.hidden = false;
    const reintentar = document.createElement("button");
    reintentar.type = "button";
    reintentar.className = "wn-button wn-button--secondary";
    reintentar.textContent = "Reintentar";
    reintentar.addEventListener("click", cargarContratosDisponibles);
    mensajeFormulario.append(document.createTextNode(" "), reintentar);
  }
}

function mostrarAviso(texto) {
  aviso.textContent = texto;
  aviso.classList.add("visible");
  cerrarMenu();
  clearTimeout(temporizadorAviso);
  temporizadorAviso = setTimeout(() => aviso.classList.remove("visible"), 2600);
}

async function cargarDisponibilidadChat() {
  try {
    const respuesta = await fetch("/api/especialistas");
    const especialistas = await respuesta.json();
    if (!respuesta.ok) {
      throw new Error(especialistas.error || "No se pudo consultar el perfil.");
    }

    const especialista = especialistas.find((elemento) => (
      elemento.id === ESPECIALISTA_ID
    ));
    if (!especialista) {
      throw new Error("No se encontró el perfil profesional.");
    }
    if (!especialista.puede_recibir_mensajes) {
      botonEnviarMensaje.textContent = "Chat no disponible";
      botonEnviarMensaje.title =
        "Este perfil de demostración no tiene una cuenta receptora.";
      return;
    }

    especialistaIdChat = especialista.id;
    botonEnviarMensaje.disabled = false;
  } catch (error) {
    console.error("No se pudo consultar la disponibilidad del chat:", error);
    botonEnviarMensaje.textContent = "Chat no disponible";
    botonEnviarMensaje.title = error.message;
  }
}

botonEnviarMensaje.addEventListener("click", () => {
  if (especialistaIdChat === null) return;
  const url = `/mensajes?especialista_id=${encodeURIComponent(especialistaIdChat)}`;
  const ventana = window.open(url, "_blank");
  if (ventana) ventana.opener = null;
  else mostrarAviso("Permite ventanas emergentes para abrir el chat.");
});

async function cargarDatosResenas() {
  const especialistaId = Number(
    new URLSearchParams(window.location.search).get("especialista_id")
  );
  if (!Number.isSafeInteger(especialistaId) || especialistaId <= 0) {
    throw new Error("Abre las reseñas desde el perfil de un especialista.");
  }

  const respuestaEspecialista = await fetch(
    `/api/especialistas/${encodeURIComponent(especialistaId)}/perfil`
  );
  const perfilEspecialista = await respuestaEspecialista.json();
  if (!respuestaEspecialista.ok) {
    throw new Error(
      perfilEspecialista.error || "No se pudo cargar el perfil profesional."
    );
  }

  ESPECIALISTA_ID = especialistaId;
  ESPECIALISTA = perfilEspecialista.name;
  document.title = `Reseñas de ${ESPECIALISTA} · WorkNet`;
  document.getElementById("nombre-especialista").textContent = ESPECIALISTA;
  document.getElementById("nombre-especialista-resumen").textContent = ESPECIALISTA;
  document.getElementById("profesion-especialista").textContent =
    perfilEspecialista.profession || "";
  document.getElementById("ciudad-especialista").textContent =
    perfilEspecialista.city || "";
  document.getElementById("descripcion-resenas").textContent =
    `Lee las opiniones de clientes de ${ESPECIALISTA}.`;
  const foto = document.getElementById("professional-photo");
  foto.textContent = ESPECIALISTA
    .split(/\s+/)
    .slice(0, 2)
    .map((parte) => parte[0] || "")
    .join("")
    .toUpperCase();
  foto.setAttribute("aria-label", `Perfil de ${ESPECIALISTA}`);

  const perfilUrl =
    `/Perfil%20Profesional/Perfil_Profesional.html?especialista_id=${especialistaId}`;
  document.getElementById("ver-perfil-profesional").href = perfilUrl;
  document.getElementById("volver-perfil").href = perfilUrl;

  try {
    const respuestaCuenta = await fetch("/api/me/profile");
    if (respuestaCuenta.ok) {
      const perfilCuenta = await respuestaCuenta.json();
      CLIENTE_ACTUAL = perfilCuenta.accountType === "client"
        ? perfilCuenta.name || ""
        : "";
      formularioResena.hidden = !CLIENTE_ACTUAL;
      document.getElementById("usuario-actual").textContent =
        CLIENTE_ACTUAL || "Mi cuenta";
      document.getElementById("usuario-profesion").textContent =
        perfilCuenta.profession || "";
      document.getElementById("usuario-ciudad").textContent =
        perfilCuenta.city || "";
      const universidad = document.getElementById("usuario-universidad");
      universidad.textContent = perfilCuenta.university || "";
      universidad.hidden = !perfilCuenta.university;
    } else {
      if (respuestaCuenta.status !== 401) {
        console.error("No se pudo cargar la cuenta actual.");
      }
      formularioResena.hidden = true;
    }
  } catch (error) {
    console.error("No se pudo cargar la cuenta actual:", error);
    formularioResena.hidden = true;
  }
}

function abrirMenu() {
  barraLateral.classList.add("open");
  fondoMenu.classList.add("visible");
  botonMenu.setAttribute("aria-expanded", "true");
}

function cerrarMenu() {
  if (usaCascara) {
    barraLateral.classList.remove("is-open");
    fondoMenu.hidden = true;
    botonMenu.setAttribute("aria-expanded", "false");
    document.body.classList.remove("wn-sidebar-open");
    document.querySelector(".wn-shell__workspace").removeAttribute("inert");
    return;
  }

  barraLateral.classList.remove("open");
  fondoMenu.classList.remove("visible");
  botonMenu.setAttribute("aria-expanded", "false");
}

let temporizadorAviso;

if (!usaCascara) {
  botonMenu.addEventListener("click", () => {
    if (barraLateral.classList.contains("open")) cerrarMenu();
    else abrirMenu();
  });
  fondoMenu.addEventListener("click", cerrarMenu);
}

contenedorFiltros.addEventListener("click", (evento) => {
  const boton = evento.target.closest("button[data-filtro]");
  if (!boton) return;
  filtro = boton.dataset.filtro;
  contenedorFiltros.querySelectorAll("button").forEach((elemento) => {
    elemento.classList.remove("active");
  });
  boton.classList.add("active");
  dibujarLista();
});

selectOrden.addEventListener("change", () => {
  orden = selectOrden.value;
  dibujarLista();
});

botonMas.addEventListener("click", () => {
  expandido = true;
  dibujarLista();
});

lista.addEventListener("click", (evento) => {
  const boton = evento.target.closest("button[data-util]");
  if (boton) {
    const id = Number(boton.dataset.util);
    if (marcadasUtiles.has(id)) marcadasUtiles.delete(id);
    else marcadasUtiles.add(id);
    dibujarLista();
    return;
  }

  const botonEditar = evento.target.closest("button[data-editar]");
  if (botonEditar) {
    const formulario = lista.querySelector(
      `form[data-form-edicion="${botonEditar.dataset.editar}"]`
    );
    formulario.hidden = !formulario.hidden;
    botonEditar.setAttribute("aria-expanded", String(!formulario.hidden));
    return;
  }

  const botonCancelar = evento.target.closest("button[data-cancelar]");
  if (botonCancelar) {
    const formulario = lista.querySelector(
      `form[data-form-edicion="${botonCancelar.dataset.cancelar}"]`
    );
    formulario.reset();
    formulario.hidden = true;
    lista.querySelector(
      `button[data-editar="${botonCancelar.dataset.cancelar}"]`
    ).setAttribute("aria-expanded", "false");
    return;
  }

  const botonEliminar = evento.target.closest("button[data-eliminar]");
  if (botonEliminar) {
    eliminarResena(Number(botonEliminar.dataset.eliminar), botonEliminar);
  }
});

lista.addEventListener("submit", (evento) => {
  const formulario = evento.target.closest("form[data-form-edicion]");
  if (!formulario) return;
  evento.preventDefault();
  modificarResena(formulario);
});

async function modificarResena(formulario) {
  const id = formulario.dataset.formEdicion;
  const datos = {
    calificacion: Number(formulario.elements.calificacion.value),
    comentario: formulario.elements.comentario.value.trim()
  };
  const mensaje = formulario.querySelector(".review-form-message");

  try {
    const respuesta = await fetch(`/api/resenas/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos)
    });
    const resultado = await respuesta.json();
    if (!respuesta.ok) {
      throw new Error(resultado.error || "No se pudo modificar la reseña.");
    }

    await cargarResenas();
    mostrarAviso("Reseña modificada.");
  } catch (error) {
    mensaje.textContent = error.message;
    mensaje.classList.add("error");
    mensaje.setAttribute("role", "alert");
    mensaje.hidden = false;
  }
}

async function eliminarResena(id, boton) {
  const resena = resenas.find((elemento) => elemento.id === id);
  if (!resena || !window.confirm("¿Quieres eliminar esta reseña?")) return;

  try {
    const respuesta = await fetch(`/api/resenas/${id}`, {
      method: "DELETE",
    });
    const resultado = await respuesta.json();
    if (!respuesta.ok) {
      throw new Error(resultado.error || "No se pudo eliminar la reseña.");
    }

    await cargarResenas();
    await cargarContratosDisponibles();
    mostrarAviso("Reseña eliminada.");
  } catch (error) {
    const tarjeta = boton.closest(".review-card");
    let mensaje = tarjeta.querySelector(".review-delete-message");
    if (!mensaje) {
      mensaje = document.createElement("p");
      mensaje.className = "review-form-message error review-delete-message";
      mensaje.setAttribute("role", "alert");
      tarjeta.append(mensaje);
    }
    mensaje.textContent = error.message;
  }
}

formularioResena.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  mensajeFormulario.hidden = true;

  const formulario = new FormData(formularioResena);
  const opcionContrato = selectorContrato.selectedOptions[0];
  if (!opcionContrato || !opcionContrato.value) {
    mensajeFormulario.textContent = "Selecciona un contrato para publicar la reseña.";
    mensajeFormulario.classList.add("error");
    mensajeFormulario.hidden = false;
    return;
  }
  const datos = {
    contrato_id: Number(formulario.get("contrato_id")),
    calificacion: Number(formulario.get("calificacion")),
    comentario: formulario.get("comentario").trim()
  };

  try {
    const respuesta = await fetch("/api/resenas", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos)
    });
    const resultado = await respuesta.json();
    if (!respuesta.ok) {
      throw new Error(resultado.error || "No se pudo publicar la reseña.");
    }

    formularioResena.reset();
    mensajeFormulario.textContent = "Reseña publicada.";
    mensajeFormulario.classList.remove("error");
    mensajeFormulario.setAttribute("role", "status");
    mensajeFormulario.hidden = false;
    await cargarResenas();
    await cargarContratosDisponibles();
  } catch (error) {
    mensajeFormulario.textContent = error.message;
    mensajeFormulario.classList.add("error");
    mensajeFormulario.setAttribute("role", "alert");
    mensajeFormulario.hidden = false;
  }
});

document.querySelectorAll("[data-aviso]").forEach((boton) => {
  boton.addEventListener("click", () => mostrarAviso(boton.dataset.aviso));
});

document.querySelectorAll("[data-prevenir]").forEach((enlace) => {
  enlace.addEventListener("click", (evento) => evento.preventDefault());
});

async function iniciarResenas() {
  lista.setAttribute("aria-busy", "true");
  lista.textContent = "Cargando reseñas...";
  try {
    await cargarDatosResenas();
    await Promise.all([
      cargarResenas(),
      cargarContratosDisponibles(),
      cargarDisponibilidadChat(),
    ]);
  } catch (error) {
    console.error("No se pudieron cargar las reseñas:", error);
    mostrarErrorLista(error.message, iniciarResenas);
    formularioResena.hidden = true;
    botonEnviarMensaje.disabled = true;
  }
}

iniciarResenas();
