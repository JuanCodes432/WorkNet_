/* ==========================================================
   Worknet · Mensajes
   ========================================================== */

(() => {
  "use strict";

  const conversaciones = [];
  let activaId = null;

  const $lista = document.getElementById("listaChats");
  const $conteo = document.getElementById("conteoChats");
  const $buscar = document.getElementById("buscarChats");
  const $historial = document.getElementById("historial");
  const $form = document.getElementById("formMensaje");
  const $texto = document.getElementById("textoMensaje");
  const $chatFoto = document.getElementById("chatFoto");
  const $chatFotoPerfil = document.getElementById("chatFotoPerfil");
  const $chatNombre = document.getElementById("chatNombre");
  const $chatSub = document.getElementById("chatSubtitulo");
  const $badgeEspecialista = document.getElementById("badgeEspecialista");
  const $estado = document.getElementById("estadoMensajes");
  const $enviar = $form.querySelector('[type="submit"]');
  const $verPerfil = document.getElementById("verPerfil");
  const $chatDemoNotice = document.getElementById("chatDemoNotice");
  const $contratar = document.getElementById("contratarChat");
  const $acuerdoPrecio = document.getElementById("acuerdoPrecio");
  const $estadoPrecio = document.getElementById("estadoPrecio");
  const $formPrecio = document.getElementById("formPrecio");
  const $precioPropuesto = document.getElementById("precioPropuesto");
  const $aceptarPrecio = document.getElementById("aceptarPrecio");
  const $cuentaFoto = document.getElementById("cuentaFoto");
  const $cuentaNombre = document.getElementById("cuentaNombre");
  const $cuentaProfesion = document.getElementById("cuentaProfesion");
  const $cuentaCiudad = document.getElementById("cuentaCiudad");
  const $cuentaUniversidad = document.getElementById("cuentaUniversidad");
  const $avatarCuenta = $cuentaFoto.closest(".avatar");
  const SVG_NS = "http://www.w3.org/2000/svg";

  function icono(id, clase) {
    const svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("class", `icon ${clase || ""}`.trim());
    const use = document.createElementNS(SVG_NS, "use");
    use.setAttribute("href", `#${id}`);
    svg.appendChild(use);
    return svg;
  }

  function el(tag, clase, texto) {
    const nodo = document.createElement(tag);
    if (clase) nodo.className = clase;
    if (texto !== undefined) nodo.textContent = texto;
    return nodo;
  }

  function iniciales(nombre) {
    return String(nombre || "WorkNet")
      .trim()
      .split(/\s+/)
      .slice(0, 2)
      .map(parte => parte[0] || "")
      .join("")
      .toUpperCase();
  }

  function foto(src, tamano, nombre) {
    const cont = el("div", `foto foto--${tamano}`);
    cont.setAttribute("role", "img");
    cont.setAttribute("aria-label", `Foto de ${nombre || "usuario"}`);
    if (!src) {
      cont.textContent = iniciales(nombre);
      return cont;
    }

    const img = document.createElement("img");
    img.src = src;
    img.alt = "";
    img.addEventListener("error", () => {
      cont.textContent = iniciales(nombre);
    }, { once: true });
    cont.appendChild(img);
    return cont;
  }

  function renderFotoChat(contenedor, src, nombre) {
    contenedor.replaceChildren();
    contenedor.setAttribute("role", "img");
    contenedor.setAttribute("aria-label", `Foto de ${nombre || "usuario"}`);
    if (!src) {
      contenedor.textContent = iniciales(nombre);
      return;
    }

    const imagen = document.createElement("img");
    imagen.src = src;
    imagen.alt = "";
    imagen.addEventListener("error", () => {
      contenedor.textContent = iniciales(nombre);
    }, { once: true });
    contenedor.appendChild(imagen);
  }

  function normalizar(texto) {
    return String(texto || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();
  }

  function urlPerfil(conversacion) {
    if (!conversacion || conversacion.es_especialista || !conversacion.especialista_id) {
      return "";
    }
    return `/Perfil%20Profesional/Perfil_Profesional.html?especialista_id=${encodeURIComponent(conversacion.especialista_id)}`;
  }

  function actualizarEnlacesPerfil(conversacion) {
    const href = urlPerfil(conversacion);
    if (href) {
      $chatFotoPerfil.href = href;
      $chatFotoPerfil.setAttribute("aria-label", `Ver perfil de ${conversacion.nombre}`);
      $chatNombre.href = href;
    } else {
      $chatFotoPerfil.removeAttribute("href");
      $chatFotoPerfil.removeAttribute("aria-label");
      $chatNombre.removeAttribute("href");
    }
    $verPerfil.hidden = !href;
    if (href) $verPerfil.href = href;
    else $verPerfil.removeAttribute("href");
  }

  function formatearFecha(fecha) {
    const valor = new Date(fecha);
    if (Number.isNaN(valor.getTime())) return "";
    return new Intl.DateTimeFormat("es-CO", {
      dateStyle: "medium",
      timeStyle: "short",
    }).format(valor);
  }

  function formatearPrecio(precio) {
    return new Intl.NumberFormat("es-CO", {
      style: "currency",
      currency: "COP",
      maximumFractionDigits: 2,
    }).format(precio);
  }

  function mostrarEstado(texto, esError = false) {
    $estado.textContent = texto;
    $estado.classList.toggle("mensaje-estado--error", esError);
    $estado.hidden = !texto;
  }

  async function api(path, options = {}) {
    const response = await fetch(path, {
      credentials: "same-origin",
      ...options,
      headers: {
        Accept: "application/json",
        ...(options.headers || {}),
      },
    });

    let resultado = null;
    if (response.status !== 204) {
      try {
        resultado = await response.json();
      } catch {
        throw new Error("El servidor devolvió una respuesta no válida.");
      }
    }
    if (!response.ok) {
      const error = new Error(
        resultado && typeof resultado.error === "string"
          ? resultado.error
          : `No se pudo completar la solicitud (HTTP ${response.status}).`,
      );
      error.status = response.status;
      throw error;
    }
    return resultado;
  }

  function actualizarPerfil(profile) {
    $cuentaNombre.textContent = profile.name || "Mi cuenta";
    $cuentaProfesion.textContent = profile.profession || "";
    $cuentaCiudad.textContent = profile.city || "";
    $cuentaUniversidad.textContent = profile.university || "";
    $cuentaUniversidad.hidden = !profile.university;
    $cuentaFoto.onload = null;
    $cuentaFoto.onerror = null;
    if (profile.photoUrl) {
      $cuentaFoto.hidden = true;
      $avatarCuenta.querySelector("svg").hidden = false;
      $cuentaFoto.onload = () => {
        $cuentaFoto.hidden = false;
        $avatarCuenta.querySelector("svg").hidden = true;
      };
      $cuentaFoto.onerror = () => {
        $cuentaFoto.hidden = true;
        $avatarCuenta.querySelector("svg").hidden = false;
      };
      $cuentaFoto.src = profile.photoUrl;
    } else {
      $cuentaFoto.removeAttribute("src");
      $cuentaFoto.alt = "";
      $cuentaFoto.hidden = true;
      $avatarCuenta.querySelector("svg").hidden = false;
    }
  }

  function ultimoMensaje(conversacion) {
    return conversacion.mensajes.length
      ? conversacion.mensajes[conversacion.mensajes.length - 1].texto
      : "Aún no hay mensajes.";
  }

  function renderLista(filtro = "") {
    $lista.replaceChildren();
    const consulta = normalizar(filtro.trim());
    const visibles = conversaciones.filter(conversacion =>
      !consulta ||
      normalizar(
        `${conversacion.nombre} ${conversacion.oficio} ${ultimoMensaje(conversacion)}`,
      ).includes(consulta)
    );
    $conteo.textContent = conversaciones.length;

    if (!visibles.length) {
      $lista.appendChild(el(
        "p",
        "lista__vacia",
        conversaciones.length
          ? "No se encontraron conversaciones."
          : "Aún no tienes chats. Busca un especialista para iniciar uno.",
      ));
      return;
    }

    visibles.forEach(conversacion => {
      const boton = el("button", "conversacion");
      boton.type = "button";
      boton.dataset.id = conversacion.id;
      if (conversacion.id === activaId) boton.classList.add("conversacion--activa");

      const info = el("div", "conversacion__info");
      const nombre = el("div", "conversacion__nombre", conversacion.nombre);
      const fecha = formatearFecha(conversacion.tiempo);
      const preview = ultimoMensaje(conversacion) + (fecha ? ` · ${fecha}` : "");
      info.append(
        nombre,
        el("span", "conversacion__oficio", conversacion.oficio),
        el("span", "conversacion__preview", preview),
      );
      boton.append(
        foto(conversacion.foto, 44, conversacion.nombre),
        info,
      );
      boton.addEventListener("click", () => abrirConversacion(conversacion.id));
      $lista.appendChild(boton);
    });
  }

  function crearMensaje(mensaje, conversacion) {
    const fila = el("div", `mensaje mensaje--${mensaje.de}`);
    if (mensaje.de === "otro") {
      fila.appendChild(foto(conversacion.foto, 30, conversacion.nombre));
    }
    const burbuja = el("div", `burbuja burbuja--${mensaje.de}`);
    if (mensaje.tipo === "propuesta_precio" || mensaje.tipo === "precio_acordado") {
      burbuja.classList.add("burbuja--acuerdo");
    }
    burbuja.appendChild(el("span", "burbuja__texto", mensaje.texto));

    const fecha = formatearFecha(mensaje.fecha);
    if (fecha) {
      const hora = el("time", "burbuja__fecha", fecha);
      hora.dateTime = mensaje.fecha;
      burbuja.appendChild(hora);
    }

    if (mensaje.de === "yo" && mensaje.tipo === "mensaje") {
      const eliminar = el("button", "burbuja__eliminar", "Eliminar");
      eliminar.type = "button";
      eliminar.dataset.deleteMessage = mensaje.id;
      eliminar.setAttribute("aria-label", "Eliminar mensaje para todos");
      burbuja.appendChild(eliminar);
    }
    fila.appendChild(burbuja);
    return fila;
  }

  function renderChat(conversacion) {
    actualizarEnlacesPerfil(conversacion);
    $chatDemoNotice.hidden = !conversacion || !conversacion.es_demo;
    if (!conversacion) {
      renderFotoChat($chatFoto, "", "WorkNet");
      $chatNombre.textContent = "Selecciona una conversación";
      $chatSub.textContent = "";
      $historial.replaceChildren(el(
        "p",
        "lista__vacia",
        "Selecciona un chat o busca un especialista para escribirle.",
      ));
      $enviar.disabled = true;
      $texto.disabled = true;
      $verPerfil.hidden = true;
      $contratar.hidden = true;
      $acuerdoPrecio.hidden = true;
      $badgeEspecialista.hidden = true;
      return;
    }

    renderFotoChat($chatFoto, conversacion.foto, conversacion.nombre);
    $chatNombre.textContent = conversacion.nombre;
    $badgeEspecialista.hidden = conversacion.es_especialista;
    $chatSub.textContent = [conversacion.oficio, conversacion.ubicacion]
      .filter(Boolean)
      .join(" · ");
    $enviar.disabled = false;
    $texto.disabled = false;

    $contratar.hidden = !conversacion.puede_contratar;
    if (conversacion.puede_contratar) {
      const parametros = new URLSearchParams({
        especialista_id: conversacion.especialista_id,
        conversacion_id: conversacion.id,
      });
      $contratar.href = `/contratar?${parametros}`;
    }

    const hayAcuerdo = conversacion.precio_acordado !== null &&
      conversacion.precio_acordado !== undefined;
    const puedeNegociar = conversacion.puede_proponer_precio ||
      conversacion.precio_propuesto !== null &&
      conversacion.precio_propuesto !== undefined;
    $acuerdoPrecio.hidden = !puedeNegociar && !hayAcuerdo;
    $formPrecio.hidden = !conversacion.puede_proponer_precio;
    $aceptarPrecio.hidden = !conversacion.puede_aceptar_precio;

    if (conversacion.contrato_id) {
      $estadoPrecio.textContent = `Contrato #${conversacion.contrato_id} creado.`;
      $formPrecio.hidden = true;
      $aceptarPrecio.hidden = true;
    } else if (hayAcuerdo) {
      $estadoPrecio.textContent =
        `Precio acordado: ${formatearPrecio(conversacion.precio_acordado)}.`;
    } else if (conversacion.precio_propuesto !== null &&
      conversacion.precio_propuesto !== undefined) {
      $estadoPrecio.textContent = conversacion.puede_aceptar_precio
        ? `Propuesta recibida: ${formatearPrecio(conversacion.precio_propuesto)}.`
        : `Esperando respuesta a la propuesta de ${formatearPrecio(conversacion.precio_propuesto)}.`;
    } else {
      $estadoPrecio.textContent = "Acuerden el precio para habilitar la contratación.";
    }

    $historial.replaceChildren();
    const inicio = el("div", "inicio-chat");
    const iconoWrap = el("div", "inicio-chat__icono");
    iconoWrap.appendChild(icono("i-message-circle"));
    inicio.append(
      iconoWrap,
      el("p", "inicio-chat__evento", "Iniciaste este chat."),
      el("p", "inicio-chat__fecha", formatearFecha(conversacion.inicio)),
    );
    $historial.appendChild(inicio);
    conversacion.mensajes.forEach(mensaje =>
      $historial.appendChild(crearMensaje(mensaje, conversacion))
    );
    bajarAlFinal(false);
  }

  function abrirConversacion(id) {
    activaId = id;
    const conversacion = conversaciones.find(item => item.id === id);
    renderLista($buscar.value);
    if (!conversacion) return;
    renderChat(conversacion);
    const url = new URL(window.location.href);
    url.searchParams.set("conversacion_id", id);
    url.searchParams.delete("especialista_id");
    window.history.replaceState(null, "", url);
    $texto.focus();
  }

  function bajarAlFinal(suave = true) {
    $historial.scrollTo({
      top: $historial.scrollHeight,
      behavior: suave ? "smooth" : "auto",
    });
  }

  function actualizarConversacion(actualizada) {
    const indice = conversaciones.findIndex(item => item.id === actualizada.id);
    if (indice < 0) conversaciones.unshift(actualizada);
    else conversaciones.splice(indice, 1, actualizada);
    activaId = actualizada.id;
    renderLista($buscar.value);
    renderChat(actualizada);
  }

  $form.addEventListener("submit", async evento => {
    evento.preventDefault();
    const texto = $texto.value.trim();
    if (!texto) return;
    const conversacion = conversaciones.find(item => item.id === activaId);
    if (!conversacion) return;

    $enviar.disabled = true;
    mostrarEstado("");
    try {
      const mensaje = await api("/api/mensajes", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ conversacion_id: conversacion.id, texto }),
      });
      conversacion.mensajes.push(mensaje);
      conversacion.tiempo = mensaje.fecha;
      $texto.value = "";
      renderChat(conversacion);
      renderLista($buscar.value);
      bajarAlFinal();
    } catch (error) {
      mostrarEstado(error.message, true);
    } finally {
      $enviar.disabled = false;
    }
  });

  $formPrecio.addEventListener("submit", async evento => {
    evento.preventDefault();
    const conversacion = conversaciones.find(item => item.id === activaId);
    if (!conversacion) return;
    const precio = Number($precioPropuesto.value);
    const boton = $formPrecio.querySelector('[type="submit"]');
    boton.disabled = true;
    mostrarEstado("");
    try {
      const actualizada = await api(
        `/api/mensajes/${encodeURIComponent(conversacion.id)}/precio`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ accion: "proponer", precio }),
        },
      );
      actualizarConversacion(actualizada);
      mostrarEstado("La propuesta de precio se envió al chat.");
    } catch (error) {
      mostrarEstado(error.message, true);
    } finally {
      boton.disabled = false;
    }
  });

  $aceptarPrecio.addEventListener("click", async () => {
    const conversacion = conversaciones.find(item => item.id === activaId);
    if (!conversacion) return;
    $aceptarPrecio.disabled = true;
    mostrarEstado("");
    try {
      const actualizada = await api(
        `/api/mensajes/${encodeURIComponent(conversacion.id)}/precio`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ accion: "aceptar" }),
        },
      );
      actualizarConversacion(actualizada);
      mostrarEstado("Precio acordado. Ya pueden continuar con la contratación.");
    } catch (error) {
      mostrarEstado(error.message, true);
    } finally {
      $aceptarPrecio.disabled = false;
    }
  });

  $historial.addEventListener("click", async evento => {
    const boton = evento.target.closest("[data-delete-message]");
    if (!boton || boton.disabled) return;
    if (!window.confirm("¿Eliminar este mensaje para todos? Esta acción no se puede deshacer.")) {
      return;
    }
    const conversacion = conversaciones.find(item => item.id === activaId);
    if (!conversacion) return;

    boton.disabled = true;
    mostrarEstado("");
    try {
      await api(`/api/mensajes/${encodeURIComponent(boton.dataset.deleteMessage)}`, {
        method: "DELETE",
      });
      conversacion.mensajes = conversacion.mensajes.filter(
        mensaje => mensaje.id !== boton.dataset.deleteMessage,
      );
      renderChat(conversacion);
      renderLista($buscar.value);
      mostrarEstado("Mensaje eliminado para todos.");
    } catch (error) {
      mostrarEstado(error.message, true);
    } finally {
      boton.disabled = false;
    }
  });

  $buscar.addEventListener("input", () => renderLista($buscar.value));

  async function refrescarConversaciones() {
    try {
      const nuevas = await api("/api/mensajes");
      const anterior = conversaciones.find(item => item.id === activaId);
      const anteriorSerializado = anterior ? JSON.stringify(anterior) : "";
      conversaciones.splice(0, conversaciones.length, ...nuevas);
      renderLista($buscar.value);
      const actual = conversaciones.find(item => item.id === activaId);
      if (actual && JSON.stringify(actual) !== anteriorSerializado) {
        renderChat(actual);
      }
    } catch (error) {
      if (error.status === 401) irAIniciarSesion();
      else mostrarEstado(`No se pudieron cargar los chats: ${error.message}`, true);
    }
  }

  function irAIniciarSesion() {
    const destino = `${window.location.pathname}${window.location.search}`;
    window.location.assign(
      `/Perfil%20Profesional/Iniciar_Sesion.html?next=${encodeURIComponent(destino)}`,
    );
  }

  async function iniciar() {
    $historial.setAttribute("aria-busy", "true");
    try {
      const parametros = new URLSearchParams(window.location.search);
      const especialistaId = parametros.get("especialista_id");
      let conversacionSolicitada = parametros.get("conversacion_id");
      if (especialistaId) {
        const creada = await api("/api/mensajes/iniciar", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ especialista_id: Number(especialistaId) }),
        });
        conversacionSolicitada = creada.id;
        const url = new URL(window.location.href);
        url.searchParams.delete("especialista_id");
        url.searchParams.set("conversacion_id", creada.id);
        window.history.replaceState(null, "", url);
      }

      const [perfil, resultado] = await Promise.all([
        api("/api/me/profile"),
        api("/api/mensajes"),
      ]);
      if (!Array.isArray(resultado)) {
        throw new Error("El servidor devolvió una lista de mensajes no válida.");
      }
      actualizarPerfil(perfil);
      conversaciones.push(...resultado);
      activaId = conversacionSolicitada ||
        (conversaciones.length ? conversaciones[0].id : null);
      renderLista();
      renderChat(conversaciones.find(item => item.id === activaId) || null);
      window.setInterval(refrescarConversaciones, 5000);
    } catch (error) {
      if (error.status === 401) {
        irAIniciarSesion();
        return;
      }
      renderLista();
      renderChat(null);
      mostrarEstado(error.message, true);
    } finally {
      $historial.setAttribute("aria-busy", "false");
    }
  }

  renderLista();
  iniciar();
})();
