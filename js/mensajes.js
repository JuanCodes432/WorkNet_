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
  const $chat = document.querySelector(".chat");
  const $contratar = document.getElementById("contratarChat");
  const $acuerdoPrecio = document.getElementById("acuerdoPrecio");
  const $estadoPrecio = document.getElementById("estadoPrecio");
  const $formPrecio = document.getElementById("formPrecio");
  const $precioPropuesto = document.getElementById("precioPropuesto");
  const $etiquetaPrecio = document.getElementById("etiquetaPrecio");
  const $servicioPropuesto = document.getElementById("servicioPropuesto");
  const $alcancePropuesto = document.getElementById("alcancePropuesto");
  const $fechaPropuesta = document.getElementById("fechaPropuesta");
  const $lugarPropuesta = document.getElementById("lugarPropuesta");
  const $condicionesPropuesta = document.getElementById("condicionesPropuesta");
  const $mensajeContraoferta = document.getElementById("mensajeContraoferta");
  const $aceptarPrecio = document.getElementById("aceptarPrecio");
  const $camposEspecialista = Array.from(
    $formPrecio.querySelectorAll("[data-solo-especialista]"),
  );
  const $camposCliente = Array.from(
    $formPrecio.querySelectorAll("[data-solo-cliente]"),
  );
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
    $estado.setAttribute("role", esError ? "alert" : "status");
    $estado.setAttribute("aria-live", esError ? "assertive" : "polite");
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
    if (mensaje.tipo === "confirmacion_finalizacion") {
      const evento = el("p", "evento-acuerdo", mensaje.texto);
      evento.setAttribute("role", "status");
      if (mensaje.servicio_id) {
        evento.append(` · Servicio #${mensaje.servicio_id}`);
      }
      const fecha = formatearFecha(mensaje.fecha);
      if (fecha) {
        const hora = el("time", "evento-acuerdo__fecha", fecha);
        hora.dateTime = mensaje.fecha;
        evento.append(" · ", hora);
      }
      return evento;
    }

    if (
      mensaje.tipo === "propuesta_servicio"
      || mensaje.tipo === "contraoferta"
      || mensaje.tipo === "propuesta_aceptada"
    ) {
      return crearEventoPropuesta(mensaje, conversacion);
    }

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

  function crearEventoPropuesta(mensaje, conversacion) {
    const propuesta = conversacion.propuestas.find(
      item => item.id === mensaje.propuesta_id,
    );
    if (!propuesta) {
      const evento = el("p", "evento-acuerdo", mensaje.texto);
      evento.setAttribute("role", "status");
      return evento;
    }

    if (mensaje.tipo === "propuesta_aceptada") {
      const evento = el(
        "p",
        "evento-acuerdo",
        `Se aceptó la propuesta ${propuesta.ronda}. El servicio quedó pendiente.`,
      );
      evento.setAttribute("role", "status");
      return evento;
    }

    const tarjeta = el("article", "tarjeta-propuesta");
    tarjeta.dataset.propuestaCard = propuesta.id;
    tarjeta.classList.toggle("tarjeta-propuesta--yo", mensaje.de === "yo");

    const encabezado = el("div", "tarjeta-propuesta__encabezado");
    const titulo = el(
      "h3",
      "",
      `${propuesta.tipo === "contraoferta" ? "Contraoferta" : "Propuesta"} · Ronda ${propuesta.ronda}`,
    );
    const estados = {
      enviada: "Enviada",
      contraoferta: "Contraoferta",
      aceptada: "Aceptada",
      reemplazada: "Reemplazada",
      rechazada: "Rechazada",
    };
    const estado = el(
      "span",
      `propuesta-estado propuesta-estado--${propuesta.estado}`,
      estados[propuesta.estado] || propuesta.estado,
    );
    encabezado.append(titulo, estado);

    const detalles = el("dl", "tarjeta-propuesta__detalles");
    [
      ["Servicio", propuesta.servicio],
      ["Alcance", propuesta.alcance],
      ["Precio", formatearPrecio(propuesta.precio)],
      ["Fecha", propuesta.fecha || "No especificada"],
      ["Lugar", propuesta.lugar || "No especificado"],
      ["Condiciones", propuesta.condiciones || "Sin condiciones adicionales"],
    ].forEach(([etiqueta, valor]) => {
      const tituloDetalle = el("dt", "", etiqueta);
      const valorDetalle = el("dd", "", valor);
      detalles.append(tituloDetalle, valorDetalle);
    });

    tarjeta.append(encabezado, detalles);
    if (propuesta.mensaje) {
      tarjeta.appendChild(
        el("p", "tarjeta-propuesta__mensaje", propuesta.mensaje),
      );
    }
    const fecha = formatearFecha(propuesta.fecha_creacion);
    if (fecha) {
      const hora = el("time", "tarjeta-propuesta__fecha", fecha);
      hora.dateTime = propuesta.fecha_creacion;
      tarjeta.appendChild(hora);
    }

    if (["aceptada", "reemplazada", "rechazada"].includes(propuesta.estado)) {
      const historial = el("details", "propuesta-historica");
      historial.classList.toggle("propuesta-historica--yo", mensaje.de === "yo");
      const resumen = el(
        "summary",
        "propuesta-historica__resumen",
        `${titulo.textContent} · ${estados[propuesta.estado]}`,
      );
      historial.append(resumen, tarjeta);
      return historial;
    }
    return tarjeta;
  }

  function renderChat(conversacion) {
    actualizarEnlacesPerfil(conversacion);
    $chatDemoNotice.hidden = !conversacion || !conversacion.es_demo;
    $acuerdoPrecio.remove();
    if (!conversacion) {
      renderFotoChat($chatFoto, "", "WorkNet");
      $chatNombre.textContent = "Selecciona una conversación";
      $chatSub.textContent = "";
      $historial.replaceChildren();
      $chat.insertBefore($acuerdoPrecio, $historial);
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

    const propuestaActual = conversacion.propuesta_actual;
    const propuestaAceptada = conversacion.propuestas.find(
      item => item.id === conversacion.propuesta_aceptada_id,
    );
    const puedeEnviar = conversacion.puede_enviar_propuesta === true;
    const puedeContraofertar = conversacion.puede_contraofertar === true;
    const puedeAceptar = conversacion.puede_aceptar_propuesta === true;
    const esEspecialista = conversacion.mi_rol === "especialista";
    const mostrarFormulario = puedeEnviar || puedeContraofertar;
    const mostrarPanel = !conversacion.es_demo && (
      mostrarFormulario
      || puedeAceptar
      || propuestaActual
      || propuestaAceptada
      || conversacion.contrato_id
      || conversacion.precio_propuesto !== null
    );

    $acuerdoPrecio.hidden = !mostrarPanel;
    $formPrecio.hidden = !mostrarFormulario;
    $aceptarPrecio.hidden = !puedeAceptar;
    $aceptarPrecio.textContent = esEspecialista
      ? "Aceptar contraoferta"
      : "Aceptar propuesta";
    $formPrecio.querySelector('[type="submit"]').textContent = esEspecialista
      ? "Enviar propuesta"
      : "Enviar contraoferta";
    $camposEspecialista.forEach(campo => {
      campo.hidden = !esEspecialista || !puedeEnviar;
      campo.querySelectorAll("input, textarea").forEach(control => {
        control.disabled = campo.hidden;
      });
    });
    $camposCliente.forEach(campo => {
      campo.hidden = esEspecialista || !puedeContraofertar;
      campo.querySelectorAll("input, textarea").forEach(control => {
        control.disabled = campo.hidden;
      });
    });
    $precioPropuesto.disabled = !mostrarFormulario;
    $precioPropuesto.required = puedeEnviar;
    $precioPropuesto.placeholder = puedeContraofertar
      ? "Opcional si solo cambian condiciones"
      : "";
    $etiquetaPrecio.textContent = puedeContraofertar
      ? "Precio de la contraoferta (COP)"
      : "Precio de la propuesta (COP)";
    $condicionesPropuesta.disabled = !mostrarFormulario;
    $estadoPrecio.textContent = propuestaActual
      ? `Propuesta ${propuestaActual.ronda}: ${
        propuestaActual.estado === "contraoferta"
          ? "contraoferta del cliente"
          : "enviada por el especialista"
      }.`
      : conversacion.contrato_id
        ? `Servicio #${conversacion.contrato_id} creado al aceptar el acuerdo.`
        : puedeEnviar
          ? "Completa los términos para enviar una propuesta de servicio."
          : conversacion.precio_propuesto !== null
            ? "El acuerdo anterior requiere una propuesta completa en este chat."
            : "La propuesta aceptada se conservará en el historial del chat.";

    $contratar.hidden = !mostrarPanel;
    $contratar.href = "#acuerdoPrecio";
    $contratar.textContent = puedeEnviar
      ? "Crear propuesta"
      : puedeContraofertar
        ? "Responder propuesta"
        : "Ver propuesta";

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
    const idPropuestaVisible = propuestaActual?.id
      || conversacion.propuesta_aceptada_id;
    const tarjetaActual = idPropuestaVisible
      ? Array.from($historial.querySelectorAll("[data-propuesta-card]"))
        .find(tarjeta => tarjeta.dataset.propuestaCard === idPropuestaVisible)
      : null;
    if (tarjetaActual && !tarjetaActual.closest("details.propuesta-historica")) {
      tarjetaActual.appendChild($acuerdoPrecio);
    } else {
      $chat.insertBefore($acuerdoPrecio, $historial);
    }
    bajarAlFinal(false);
  }

  function abrirConversacion(id) {
    if (activaId !== id) $formPrecio.reset();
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
    const esEspecialista = conversacion.mi_rol === "especialista";
    const propuesta = conversacion.propuesta_actual;
    const datos = {
      precio: Number($precioPropuesto.value),
    };
    let ruta = `/api/mensajes/${encodeURIComponent(conversacion.id)}/propuestas`;
    if (esEspecialista) {
      datos.servicio = $servicioPropuesto.value.trim();
      datos.alcance = $alcancePropuesto.value.trim();
      datos.fecha = $fechaPropuesta.value;
      datos.lugar = $lugarPropuesta.value.trim();
      datos.condiciones = $condicionesPropuesta.value.trim();
    } else {
      if (!propuesta) return;
      ruta += `/${encodeURIComponent(propuesta.id)}/contraoferta`;
      if ($precioPropuesto.value.trim()) {
        datos.precio = Number($precioPropuesto.value);
      } else {
        delete datos.precio;
      }
      const condiciones = $condicionesPropuesta.value.trim();
      if (condiciones) datos.condiciones = condiciones;
      datos.mensaje = $mensajeContraoferta.value.trim();
      if (datos.precio === undefined && !datos.condiciones) {
        mostrarEstado("Indica un precio o nuevas condiciones.", true);
        $condicionesPropuesta.focus();
        return;
      }
    }

    const boton = $formPrecio.querySelector('[type="submit"]');
    boton.disabled = true;
    mostrarEstado("");
    try {
      const actualizada = await api(ruta, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(datos),
      });
      actualizarConversacion(actualizada);
      $formPrecio.reset();
      mostrarEstado(esEspecialista
        ? "La propuesta de servicio quedó registrada en el chat."
        : "La contraoferta quedó registrada en el chat.");
    } catch (error) {
      mostrarEstado(error.message, true);
    } finally {
      boton.disabled = false;
    }
  });

  $aceptarPrecio.addEventListener("click", async () => {
    const conversacion = conversaciones.find(item => item.id === activaId);
    if (!conversacion || !conversacion.propuesta_actual) return;
    $aceptarPrecio.disabled = true;
    mostrarEstado("");
    try {
      const resultado = await api(
        `/api/mensajes/${encodeURIComponent(conversacion.id)}/propuestas/` +
        `${encodeURIComponent(conversacion.propuesta_actual.id)}/aceptar`,
        { method: "POST" },
      );
      actualizarConversacion(resultado.conversacion);
      mostrarEstado(
        `Acuerdo aceptado. Se creó el servicio #${resultado.servicio.id} pendiente.`,
      );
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
