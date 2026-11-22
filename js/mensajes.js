/* ==========================================================
   Worknet · Mensajes
   ========================================================== */

(() => {
  "use strict";

  const conversaciones = [];
  let activaId = null;

  /* ---------- Referencias al DOM ---------- */
  const $lista      = document.getElementById("listaChats");
  const $conteo     = document.getElementById("conteoChats");
  const $buscar     = document.getElementById("buscarChats");
  const $historial  = document.getElementById("historial");
  const $form       = document.getElementById("formMensaje");
  const $texto      = document.getElementById("textoMensaje");
  const $chatFoto   = document.getElementById("chatFoto");
  const $chatNombre = document.getElementById("chatNombre");
  const $chatSub    = document.getElementById("chatSubtitulo");
  const $estado     = document.getElementById("estadoMensajes");
  const $enviar     = $form.querySelector('[type="submit"]');

  /* ---------- Utilidades ---------- */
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

  function foto(src, tamano) {
    const cont = el("div", `foto foto--${tamano}`);
    if (!src) return cont;

    const img = document.createElement("img");
    img.src = src;
    img.alt = "";
    // Si la imagen no existe, se oculta y queda el fondo del avatar
    img.addEventListener("error", () => { img.style.display = "none"; });
    cont.appendChild(img);
    return cont;
  }

  function normalizar(s) {
    return s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  }

  function formatearFecha(fecha) {
    const valor = new Date(fecha);
    if (Number.isNaN(valor.getTime())) return "";
    return new Intl.DateTimeFormat("es-CO", {
      dateStyle: "medium",
      timeStyle: "short"
    }).format(valor);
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
        ...(options.headers || {})
      }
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
      throw new Error(
        resultado && typeof resultado.error === "string"
          ? resultado.error
          : `No se pudo completar la solicitud (HTTP ${response.status}).`
      );
    }
    return resultado;
  }

  function ultimoMensaje(conv) {
    return conv.mensajes.length
      ? conv.mensajes[conv.mensajes.length - 1].texto
      : "Aún no hay mensajes.";
  }

  /* ---------- Lista de conversaciones ---------- */
  function renderLista(filtro = "") {
    $lista.replaceChildren();
    const q = normalizar(filtro.trim());

    const visibles = conversaciones.filter(c =>
      !q || normalizar(`${c.nombre} ${c.oficio} ${ultimoMensaje(c)}`).includes(q)
    );

    $conteo.textContent = conversaciones.length;

    if (!visibles.length) {
      $lista.appendChild(el("p", "lista__vacia", "No se encontraron conversaciones."));
      return;
    }

    visibles.forEach(conv => {
      const btn = el("button", "conversacion");
      btn.type = "button";
      btn.dataset.id = conv.id;
      if (conv.id === activaId) btn.classList.add("conversacion--activa");

      const info = el("div", "conversacion__info");

      const nombre = el("div", "conversacion__nombre");
      nombre.appendChild(el("span", "", conv.nombre));
      nombre.appendChild(icono("i-badge-check"));

      const fecha = formatearFecha(conv.tiempo);
      const preview = ultimoMensaje(conv) + (fecha ? ` · ${fecha}` : "");

      info.append(
        nombre,
        el("span", "conversacion__oficio", conv.oficio),
        el("span", "conversacion__preview", preview)
      );

      btn.append(foto(conv.foto, 44), info);
      btn.addEventListener("click", () => abrirConversacion(conv.id));
      $lista.appendChild(btn);
    });
  }

  /* ---------- Conversación activa ---------- */
  function crearMensaje(msg, conv) {
    if (msg.tipo === "fecha") {
      return el("div", "separador-fecha", msg.texto);
    }

    const fila = el("div", `mensaje mensaje--${msg.de}`);
    if (msg.de === "otro") fila.appendChild(foto(conv.foto, 30));
    const burbuja = el("div", `burbuja burbuja--${msg.de}`);
    burbuja.appendChild(el("span", "burbuja__texto", msg.texto));

    const fecha = formatearFecha(msg.fecha);
    if (fecha) {
      const hora = el("time", "burbuja__fecha", fecha);
      hora.dateTime = msg.fecha;
      burbuja.appendChild(hora);
    }

    if (msg.de === "yo") {
      const eliminar = el("button", "burbuja__eliminar", "Eliminar");
      eliminar.type = "button";
      eliminar.dataset.deleteMessage = msg.id;
      eliminar.setAttribute("aria-label", "Eliminar mensaje para todos");
      burbuja.appendChild(eliminar);
    }

    fila.appendChild(burbuja);
    return fila;
  }

  function renderChat(conv) {
    if (!conv) {
      $chatFoto.removeAttribute("src");
      $chatFoto.style.display = "none";
      $chatNombre.textContent = "Selecciona una conversación";
      $chatSub.textContent = "";
      document.getElementById("verPerfil").href =
        "/Perfil%20Profesional/Perfil_Profesional.html";
      $historial.replaceChildren(el("p", "lista__vacia", "No hay conversaciones disponibles."));
      $enviar.disabled = true;
      return;
    }

    if (conv.foto) {
      $chatFoto.src = conv.foto;
      $chatFoto.style.display = "";
    } else {
      $chatFoto.removeAttribute("src");
      $chatFoto.style.display = "none";
    }
    $chatNombre.textContent = conv.nombre;
    $chatSub.textContent = `${conv.oficio} · ${conv.ubicacion}`;
    document.getElementById("verPerfil").href = conv.especialista_id
      ? `/Perfil%20Profesional/Perfil_Profesional.html?especialista_id=${encodeURIComponent(conv.especialista_id)}`
      : "/Perfil%20Profesional/Perfil_Profesional.html";
    $enviar.disabled = false;

    $historial.replaceChildren();

    const inicio = el("div", "inicio-chat");
    const iconoWrap = el("div", "inicio-chat__icono");
    iconoWrap.appendChild(icono("i-message-circle"));
    inicio.append(
      iconoWrap,
      el("p", "inicio-chat__evento", "Iniciaste este chat."),
      el("p", "inicio-chat__fecha", formatearFecha(conv.inicio))
    );
    $historial.appendChild(inicio);

    conv.mensajes.forEach(m => $historial.appendChild(crearMensaje(m, conv)));
    bajarAlFinal(false);
  }

  function abrirConversacion(id) {
    activaId = id;
    renderLista($buscar.value);
    const conversacion = conversaciones.find(c => c.id === id);
    if (!conversacion) return;
    renderChat(conversacion);
    $texto.focus();
  }

  function bajarAlFinal(suave = true) {
    $historial.scrollTo({ top: $historial.scrollHeight, behavior: suave ? "smooth" : "auto" });
  }

  /* ---------- Enviar mensaje ---------- */
  $form.addEventListener("submit", async e => {
    e.preventDefault();
    const texto = $texto.value.trim();
    if (!texto) return;

    const conv = conversaciones.find(c => c.id === activaId);
    if (!conv) return;

    $enviar.disabled = true;
    mostrarEstado("");
    try {
      const mensaje = await api("/api/mensajes", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ conversacion_id: conv.id, texto })
      });
      conv.mensajes.push(mensaje);
      conv.tiempo = mensaje.fecha;
      $texto.value = "";
      renderChat(conv);
      renderLista($buscar.value);
      bajarAlFinal();
    } catch (error) {
      mostrarEstado(error.message, true);
    } finally {
      $enviar.disabled = false;
    }
  });

  $historial.addEventListener("click", async event => {
    const boton = event.target.closest("[data-delete-message]");
    if (!boton || boton.disabled) return;
    if (!window.confirm("¿Eliminar este mensaje para todos? Esta acción no se puede deshacer.")) {
      return;
    }

    const conversacion = conversaciones.find(c => c.id === activaId);
    if (!conversacion) return;

    boton.disabled = true;
    mostrarEstado("");
    try {
      await api(`/api/mensajes/${encodeURIComponent(boton.dataset.deleteMessage)}`, {
        method: "DELETE"
      });
      conversacion.mensajes = conversacion.mensajes.filter(
        mensaje => mensaje.id !== boton.dataset.deleteMessage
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

  /* ---------- Búsqueda en chats ---------- */
  $buscar.addEventListener("input", () => renderLista($buscar.value));

  /* ---------- Inicio ---------- */
  async function iniciar() {
    $historial.setAttribute("aria-busy", "true");
    try {
      const resultado = await api("/api/mensajes");
      if (!Array.isArray(resultado)) {
        throw new Error("El servidor devolvió una lista de mensajes no válida.");
      }
      conversaciones.push(...resultado);

      const parametros = new URLSearchParams(window.location.search);
      const conversacionParam = parametros.get("conversacion_id");
      const especialistaParam = parametros.get("especialista_id");
      if (conversacionParam !== null) {
        const conversacion = conversaciones.find(
          actual => actual.id === conversacionParam
        );
        if (!conversacion) {
          throw new Error("No se encontró la conversación solicitada.");
        }
        activaId = conversacion.id;
      } else if (especialistaParam !== null) {
        const especialistaId = Number(especialistaParam);
        if (!Number.isSafeInteger(especialistaId) || especialistaId <= 0) {
          throw new Error("El perfil profesional solicitado no es válido.");
        }
        const nueva = parametros.get("nueva") !== "0";

        const conversacion = await api("/api/mensajes/conversaciones", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            especialista_id: especialistaId,
            nueva
          })
        });
        const indice = conversaciones.findIndex(
          actual => actual.id === conversacion.id
        );
        if (indice === -1) {
          conversaciones.unshift(conversacion);
        } else {
          conversaciones[indice] = conversacion;
        }
        activaId = conversacion.id;
        window.history.replaceState(
          null,
          "",
          `/mensajes?conversacion_id=${encodeURIComponent(conversacion.id)}`
        );
      } else {
        activaId = conversaciones.length ? conversaciones[0].id : null;
      }

      renderLista();
      renderChat(conversaciones.find(c => c.id === activaId) || null);
    } catch (error) {
      if (error.message === "Inicia sesión para consultar tus mensajes.") {
        const returnUrl = `${window.location.pathname}${window.location.search}`;
        window.location.assign(
          `/Perfil%20Profesional/Iniciar_Sesion.html?next=${encodeURIComponent(returnUrl)}`
        );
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