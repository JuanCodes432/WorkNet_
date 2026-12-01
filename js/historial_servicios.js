(function configurarHistorialServicios() {
  "use strict";

  const lista = document.getElementById("services-list");
  const contador = document.getElementById("services-count");
  const filtroEstado = document.getElementById("filter-status");
  const titulo = document.getElementById("services-title");
  const introduccion = document.getElementById("services-intro");
  const enlaceNuevo = document.getElementById("new-service");
  const feedback = document.getElementById("service-feedback");
  const dialogoConfirmacion = document.getElementById("service-confirmation");
  const mensajeConfirmacion = document.getElementById(
    "service-confirmation-message",
  );
  const etiquetasEstado = {
    pendiente: "Pendiente",
    activo: "Activo",
    completado: "Completado",
    cancelado: "Cancelado",
    rechazado: "Rechazado",
    eliminado: "Eliminado",
  };
  let servicios = [];
  let esEspecialista = false;

  function formatearFecha(fecha) {
    if (!fecha) return "Fecha no disponible";
    const texto = String(fecha);
    const tieneHora = /[T ]\d{2}:\d{2}/.test(texto);
    const partes = /^(\d{4})-(\d{2})-(\d{2})/.exec(texto);
    const valor = tieneHora
      ? new Date(texto.includes("T") ? texto : texto.replace(" ", "T"))
      : partes
        ? new Date(Number(partes[1]), Number(partes[2]) - 1, Number(partes[3]))
        : new Date(texto);
    if (Number.isNaN(valor.getTime())) return texto;
    return new Intl.DateTimeFormat("es-CO", tieneHora
      ? { dateStyle: "medium", timeStyle: "short" }
      : { dateStyle: "medium" },
    ).format(valor);
  }

  function formatearPrecio(precio) {
    return new Intl.NumberFormat("es-CO", {
      style: "currency",
      currency: "COP",
      maximumFractionDigits: 0,
    }).format(precio);
  }

  function confirmarAccion(texto) {
    mensajeConfirmacion.textContent = texto;
    dialogoConfirmacion.returnValue = "";
    return new Promise(resolve => {
      dialogoConfirmacion.addEventListener("close", () => {
        resolve(dialogoConfirmacion.returnValue === "confirmar");
      }, { once: true });
      dialogoConfirmacion.showModal();
    });
  }

  function mostrarFeedback(texto, esError = false) {
    feedback.textContent = texto;
    feedback.hidden = !texto;
    feedback.classList.toggle("service-feedback--error", esError);
    feedback.setAttribute("role", esError ? "alert" : "status");
    feedback.setAttribute("aria-live", esError ? "assertive" : "polite");
  }

  function mostrarMensaje(texto, enlace, esError = false) {
    lista.replaceChildren();
    const mensaje = document.createElement("p");
    mensaje.className = "message";
    mensaje.textContent = texto;
    if (esError) mensaje.setAttribute("role", "alert");
    if (enlace) {
      mensaje.append(" ");
      const link = document.createElement("a");
      link.href = enlace.href;
      link.textContent = enlace.texto;
      mensaje.append(link);
    }
    lista.append(mensaje);
    if (esError) {
      const reintentar = document.createElement("button");
      reintentar.type = "button";
      reintentar.className = "wn-button wn-button--secondary";
      reintentar.textContent = "Reintentar";
      reintentar.addEventListener("click", cargarServicios);
      lista.append(reintentar);
    }
    lista.setAttribute("aria-busy", "false");
  }

  function crearTarjeta(servicio) {
    const tarjeta = document.createElement("article");
    tarjeta.className = "service-card";

    const contenido = document.createElement("div");
    contenido.className = "service-card__heading";
    const titulo = document.createElement("h3");
    titulo.textContent = servicio.servicio;
    const meta = document.createElement("p");
    meta.className = "service-meta";
    const contraparte = servicio.mi_rol === "especialista"
      ? `Cliente: ${servicio.cliente}`
      : `Especialista: ${servicio.especialista}`;
    meta.textContent = `${contraparte} · ${formatearPrecio(servicio.precio)}`;
    const imagenContraparte = servicio.mi_rol === "especialista"
      ? servicio.cliente_foto
      : servicio.especialista_foto;
    if (imagenContraparte) {
      const avatar = document.createElement("img");
      avatar.className = "service-card__avatar";
      avatar.src = imagenContraparte;
      avatar.alt = `Foto de ${contraparte.replace(/^(Cliente|Especialista): /, "")}`;
      avatar.loading = "lazy";
      contenido.append(avatar);
    }
    const detalles = document.createElement("div");
    detalles.append(titulo, meta);
    contenido.append(detalles);

    const estado = document.createElement("span");
    estado.className = `status status--${servicio.estado}`;
    estado.textContent = etiquetasEstado[servicio.estado] || servicio.estado;

    const fecha = document.createElement("p");
    fecha.className = "service-date";
    fecha.textContent = `Solicitado: ${formatearFecha(servicio.fecha_creacion)}`;

    tarjeta.append(contenido, estado, fecha);
    if (servicio.descripcion) {
      const descripcion = document.createElement("p");
      descripcion.className = "service-description";
      descripcion.textContent = servicio.descripcion;
      tarjeta.append(descripcion);
    }

    if (servicio.origen === "chat") {
      if (servicio.estado === "pendiente") {
        const espera = document.createElement("p");
        espera.className = "service-confirmation-status";
        const faltaCliente = !servicio.confirmacion_cliente_fecha;
        const faltaEspecialista = !servicio.confirmacion_especialista_fecha;
        espera.textContent = faltaCliente && faltaEspecialista
          ? "Esperando confirmación del cliente y del especialista."
          : faltaCliente
            ? "Esperando confirmación del cliente."
            : "Esperando confirmación del especialista.";
        espera.setAttribute("role", "status");
        tarjeta.append(espera);

        [
          ["confirmacion_cliente_fecha", "El cliente confirmó"],
          ["confirmacion_especialista_fecha", "El especialista confirmó"],
        ].forEach(([campo, etiqueta]) => {
          if (!servicio[campo]) return;
          const confirmacion = document.createElement("p");
          confirmacion.className = "service-confirmation-meta";
          confirmacion.textContent =
            `${etiqueta} el ${formatearFecha(servicio[campo])}`;
          tarjeta.append(confirmacion);
        });

        const campoConfirmacion = servicio.mi_rol === "cliente"
          ? "confirmacion_cliente_fecha"
          : "confirmacion_especialista_fecha";
        if (!servicio[campoConfirmacion]) {
          const confirmar = document.createElement("button");
          confirmar.type = "button";
          confirmar.className = "service-action";
          confirmar.textContent = "Confirmar finalización";
          confirmar.addEventListener("click", async () => {
            if (await confirmarAccion(
              "¿Confirmas que el servicio acordado en el chat ya finalizó?",
            )) {
              await confirmarFinalizacion(servicio, confirmar);
            }
          });
          tarjeta.append(confirmar);
        }
      }
      if (servicio.estado === "completado") {
        const recibo = document.createElement("button");
        recibo.type = "button";
        recibo.className = "service-action service-action--secondary";
        recibo.textContent = "Descargar recibo (PDF)";
        recibo.addEventListener("click", () => descargarRecibo(servicio, recibo));
        tarjeta.append(recibo);

        if (servicio.mi_rol === "cliente" && servicio.especialista_id) {
          const contratarDeNuevo = document.createElement("a");
          contratarDeNuevo.className =
            "service-action service-action--secondary";
          contratarDeNuevo.href =
            `/mensajes?especialista_id=${encodeURIComponent(
              servicio.especialista_id,
            )}`;
          contratarDeNuevo.textContent = "Contratar de nuevo";
          tarjeta.append(contratarDeNuevo);
        }
      }
    } else if (servicio.mi_rol === "especialista" &&
      ["pendiente", "activo"].includes(servicio.estado)) {
      agregarAccionesEspecialista(tarjeta, servicio);
    } else if (servicio.mi_rol === "cliente" &&
      ["pendiente", "activo"].includes(servicio.estado)) {
      const cancelar = document.createElement("button");
      cancelar.type = "button";
      cancelar.className = "service-action service-action--secondary";
      cancelar.textContent = "Cancelar servicio";
      cancelar.addEventListener("click", async () => {
        if (await confirmarAccion("¿Quieres cancelar este servicio?")) {
          actualizarServicio(servicio, { estado: "cancelado" }, cancelar);
        }
      });
      tarjeta.append(cancelar);
    }
    if (
      servicio.origen !== "chat"
      && servicio.mi_rol === "cliente"
      && servicio.estado === "completado"
    ) {
      const recibo = document.createElement("button");
      recibo.type = "button";
      recibo.className = "service-action service-action--secondary";
      recibo.textContent = "Descargar recibo";
      recibo.addEventListener("click", () => descargarRecibo(servicio, recibo));
      tarjeta.append(recibo);
    }
    return tarjeta;
  }

  async function confirmarFinalizacion(servicio, boton) {
    boton.disabled = true;
    const tarjeta = boton.closest(".service-card");
    tarjeta.querySelector(".service-error")?.remove();
    try {
      const respuesta = await fetch(
        `/api/me/contratos/${encodeURIComponent(servicio.id)}/confirmar-finalizacion`,
        {
          method: "POST",
          headers: { Accept: "application/json" },
          credentials: "same-origin",
        },
      );
      const resultado = await respuesta.json();
      if (!respuesta.ok) {
        throw new Error(
          resultado.error || "No se pudo confirmar la finalización.",
        );
      }
      servicios = servicios.map(actual =>
        actual.id === resultado.id ? resultado : actual
      );
      mostrarServicios();
      mostrarFeedback(resultado.estado === "completado"
        ? "Ambas partes confirmaron; el servicio quedó completado."
        : "Tu confirmación quedó registrada. El servicio sigue pendiente.");
    } catch (error) {
      const mensaje = document.createElement("p");
      mensaje.className = "service-error";
      mensaje.setAttribute("role", "alert");
      mensaje.textContent = error instanceof Error
        ? error.message
        : "No se pudo confirmar la finalización.";
      tarjeta.append(mensaje);
      mostrarFeedback(mensaje.textContent, true);
      boton.disabled = false;
    }
  }

  function agregarAccionesEspecialista(tarjeta, servicio) {
    const formulario = document.createElement("form");
    formulario.className = "service-actions";
    const etiqueta = document.createElement("label");
    etiqueta.textContent = "Descripción del servicio";
    const descripcion = document.createElement("textarea");
    descripcion.name = "descripcion";
    descripcion.rows = 3;
    descripcion.maxLength = 4000;
    descripcion.value = servicio.descripcion || "";
    descripcion.required = true;
    etiqueta.append(descripcion);

    const guardar = document.createElement("button");
    guardar.type = "submit";
    guardar.className = "service-action";
    guardar.textContent = servicio.estado === "pendiente"
      ? "Aceptar solicitud"
      : "Guardar descripción";
    formulario.append(etiqueta, guardar);
    formulario.addEventListener("submit", (evento) => {
      evento.preventDefault();
      const cambios = { descripcion: descripcion.value.trim() };
      if (servicio.estado === "pendiente") cambios.estado = "activo";
      actualizarServicio(servicio, cambios, guardar);
    });
    tarjeta.append(formulario);

    if (servicio.estado === "pendiente") {
      const rechazar = document.createElement("button");
      rechazar.type = "button";
      rechazar.className = "service-action service-action--secondary";
      rechazar.textContent = "Rechazar solicitud";
      rechazar.addEventListener("click", async () => {
        if (await confirmarAccion("¿Quieres rechazar esta solicitud?")) {
          actualizarServicio(servicio, { estado: "rechazado" }, rechazar);
        }
      });
      tarjeta.append(rechazar);
    } else {
      const completar = document.createElement("button");
      completar.type = "button";
      completar.className = "service-action";
      completar.textContent = "Marcar servicio como completado";
      completar.addEventListener("click", async () => {
        if (!descripcion.value.trim()) {
          descripcion.reportValidity();
          return;
        }
        if (await confirmarAccion("¿Confirmas que el servicio fue completado?")) {
          actualizarServicio(servicio, {
            descripcion: descripcion.value.trim(),
            estado: "completado",
          }, completar);
        }
      });
      tarjeta.append(completar);
    }
  }

  async function actualizarServicio(servicio, cambios, boton) {
    boton.disabled = true;
    const errorAnterior = lista.querySelector(".service-error");
    if (errorAnterior) errorAnterior.remove();
    try {
      const respuesta = await fetch(`/api/me/contratos/${encodeURIComponent(servicio.id)}`, {
        method: "PATCH",
        headers: {
          Accept: "application/json",
          "Content-Type": "application/json",
        },
        credentials: "same-origin",
        body: JSON.stringify(cambios),
      });
      const resultado = await respuesta.json();
      if (!respuesta.ok) {
        throw new Error(resultado.error || "No se pudo actualizar el servicio.");
      }
      servicios = servicios.map((actual) => (
        actual.id === resultado.id ? resultado : actual
      ));
      mostrarServicios();
      mostrarFeedback(resultado.estado === "completado"
        ? "El servicio quedó marcado como completado."
        : "Se actualizó el servicio.");
    } catch (error) {
      const mensaje = document.createElement("p");
      mensaje.className = "service-error";
      mensaje.setAttribute("role", "alert");
      mensaje.textContent = error.message;
      boton.closest(".service-card").append(mensaje);
      mostrarFeedback(error.message, true);
      boton.disabled = false;
    }
  }

  async function descargarInforme(servicio, boton) {
    boton.disabled = true;
    const tarjeta = boton.closest(".service-card");
    tarjeta.querySelector(".service-error")?.remove();
    try {
      const respuesta = await fetch(
        `/api/me/contratos/${encodeURIComponent(servicio.id)}/informe`,
        { headers: { Accept: "text/html" }, credentials: "same-origin" },
      );
      if (!respuesta.ok) {
        let detalle = null;
        try {
          detalle = await respuesta.json();
        } catch {
          detalle = null;
        }
        throw new Error(
          detalle?.error || `No se pudo descargar el informe (HTTP ${respuesta.status}).`,
        );
      }
      if (!(respuesta.headers.get("Content-Type") || "").includes("text/html")) {
        throw new Error("El servidor no devolvió un informe HTML válido.");
      }

      const archivo = await respuesta.blob();
      const url = URL.createObjectURL(archivo);
      const enlace = document.createElement("a");
      enlace.href = url;
      enlace.download = `informe-servicio-${servicio.id}.html`;
      document.body.append(enlace);
      enlace.click();
      enlace.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      mostrarFeedback("El informe del servicio se descargó.");
    } catch (error) {
      const mensaje = document.createElement("p");
      mensaje.className = "service-error";
      mensaje.setAttribute("role", "alert");
      mensaje.textContent = error instanceof Error
        ? error.message
        : "No se pudo descargar el informe.";
      tarjeta.append(mensaje);
      mostrarFeedback(mensaje.textContent, true);
    } finally {
      boton.disabled = false;
    }
  }

  async function descargarRecibo(servicio, boton) {
    boton.disabled = true;
    try {
      const respuesta = await fetch(
        `/api/me/contratos/${encodeURIComponent(servicio.id)}/recibo`,
        { headers: { Accept: "application/pdf" }, credentials: "same-origin" },
      );
      if (!respuesta.ok) {
        let detalle = null;
        try {
          detalle = await respuesta.json();
        } catch {
          detalle = null;
        }
        const mensajeError = detalle?.error || (
          respuesta.status === 404
            ? "El servidor de esta página no reconoce la ruta de recibos. Abre WorkNet " +
              "desde http://127.0.0.1:5000 (no desde Live Server) e inicia el backend " +
              "con ./.venv/bin/python py/api.py desde la raíz del proyecto."
            : `No se pudo descargar el recibo (HTTP ${respuesta.status}).`
        );
        throw new Error(mensajeError);
      }
      if (!(respuesta.headers.get("Content-Type") || "").includes("application/pdf")) {
        throw new Error("El servidor no devolvió un recibo PDF válido.");
      }

      const archivo = await respuesta.blob();
      const url = URL.createObjectURL(archivo);
      const enlace = document.createElement("a");
      enlace.href = url;
      enlace.download = `recibo-worknet-${servicio.id}.pdf`;
      document.body.append(enlace);
      enlace.click();
      enlace.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (error) {
      const mensaje = document.createElement("p");
      mensaje.className = "service-error";
      mensaje.setAttribute("role", "alert");
      mensaje.textContent = error instanceof Error
        ? error.message
        : "No se pudo descargar el recibo.";
      boton.closest(".service-card").append(mensaje);
    } finally {
      boton.disabled = false;
    }
  }

  function mostrarServicios() {
    const estadoSeleccionado = filtroEstado.value;
    const visibles = servicios.filter(
      (servicio) => !estadoSeleccionado || servicio.estado === estadoSeleccionado,
    );
    contador.textContent = `${visibles.length} de ${servicios.length} servicios`;
    lista.replaceChildren();
    lista.setAttribute("aria-busy", "false");

    if (visibles.length === 0) {
      mostrarMensaje(
        servicios.length === 0
          ? esEspecialista
            ? "Todavía no has recibido solicitudes de servicio."
            : "Todavía no tienes servicios en tu historial."
          : "No hay servicios con ese estado.",
        servicios.length === 0 && !esEspecialista
          ? { href: "/especialistas", texto: "Explorar especialistas" }
          : null,
      );
      return;
    }

    visibles.forEach((servicio) => lista.append(crearTarjeta(servicio)));
  }

  async function cargarServicios() {
    lista.setAttribute("aria-busy", "true");
    lista.replaceChildren();
    const cargando = document.createElement("p");
    cargando.className = "message";
    cargando.textContent = "Cargando servicios…";
    lista.append(cargando);
    try {
      const respuesta = await fetch("/api/me/contratos", {
        headers: { Accept: "application/json" },
        credentials: "same-origin",
      });
      const resultado = await respuesta.json();

      if (respuesta.status === 401) {
        mostrarMensaje("Inicia sesión para consultar tu historial.", {
          href: "/Perfil%20Profesional/Iniciar_Sesion.html",
          texto: "Iniciar sesión",
        });
        contador.textContent = "Inicia sesión para continuar";
        return;
      }
      if (!respuesta.ok) {
        throw new Error(resultado.error || "No se pudo cargar el historial.");
      }

      const respuestaPerfil = await fetch("/api/me/profile", {
        headers: { Accept: "application/json" },
        credentials: "same-origin",
      });
      const perfil = await respuestaPerfil.json();
      if (!respuestaPerfil.ok) {
        throw new Error(perfil.error || "No se pudo consultar el perfil.");
      }
      esEspecialista = perfil.accountType === "specialist";
      if (esEspecialista) {
        titulo.textContent = "Solicitudes recibidas";
        introduccion.textContent =
          "Revisa las solicitudes, describe el trabajo y actualiza su estado.";
        enlaceNuevo.hidden = true;
      }

      servicios = resultado.sort((a, b) =>
        (b.fecha_creacion || "").localeCompare(a.fecha_creacion || ""),
      );
      mostrarServicios();
    } catch (error) {
      console.error(error);
      contador.textContent = "No se pudo cargar el historial";
      mostrarMensaje(
        error instanceof Error ? error.message : "Error al cargar los servicios.",
        null,
        true,
      );
    }
  }

  filtroEstado.addEventListener("change", mostrarServicios);
  cargarServicios();
})();
