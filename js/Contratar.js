const API_ESPECIALISTAS = "/api/especialistas";
const API_PERFIL = "/api/me/profile";
const API_MIS_CONTRATOS = "/api/me/contratos";
const API_MENSAJES = "/api/mensajes";

let especialistaSeleccionado = null;
let perfilCliente = null;
let conversacionAcordada = null;

document.addEventListener("DOMContentLoaded", iniciarFormulario);

async function leerRespuestaJson(respuesta) {
    const texto = await respuesta.text();
    try {
        return JSON.parse(texto);
    } catch {
        if (respuesta.status === 403) {
            throw new Error(
                "La API respondió HTTP 403 (Forbidden). Inicia WorkNet con Flask " +
                "usando `python py/api.py` y abre http://127.0.0.1:5000/ para contratar."
            );
        }
        throw new Error(
            `La API devolvió una respuesta no válida (HTTP ${respuesta.status}).`
        );
    }
}

async function iniciarFormulario() {
    const formulario = document.getElementById("form-contratacion");
    const seccion = document.querySelector(".formulario");
    formulario.addEventListener("submit", crearContrato);
    document.getElementById("reintentar-contratacion").addEventListener(
        "click",
        () => window.location.reload(),
    );

    try {
        const [respuestaPerfil, respuestaEspecialistas, respuestaMensajes] = await Promise.all([
            fetch(API_PERFIL),
            fetch(API_ESPECIALISTAS),
            fetch(API_MENSAJES),
        ]);
        const [perfil, especialistas, conversaciones] = await Promise.all([
            leerRespuestaJson(respuestaPerfil),
            leerRespuestaJson(respuestaEspecialistas),
            leerRespuestaJson(respuestaMensajes),
        ]);

        if (respuestaPerfil.status === 401) {
            mostrarError("Inicia sesión para contratar un servicio.");
            return;
        }
        if (!respuestaPerfil.ok) {
            throw new Error(perfil.error || "No se pudo consultar tu perfil.");
        }
        if (!respuestaEspecialistas.ok) {
            throw new Error(especialistas.error || "No se pudieron cargar los especialistas.");
        }

        perfilCliente = perfil;
        document.getElementById("cliente-actual").textContent =
            `Contratando como: ${perfil.name}`;

        const especialistaId = new URLSearchParams(window.location.search)
            .get("especialista_id");
        const conversacionId = new URLSearchParams(window.location.search)
            .get("conversacion_id");
        especialistaSeleccionado = especialistas.find(
            elemento => String(elemento.id) === especialistaId
        );
        conversacionAcordada = conversaciones.find(
            conversacion => conversacion.id === conversacionId
        );
        if (!especialistaSeleccionado || !conversacionAcordada) {
            mostrarError("Abre la contratación desde un chat con el precio acordado.");
            return;
        }
        if (
            !conversacionAcordada.puede_contratar &&
            !conversacionAcordada.contrato_id
        ) {
            mostrarError("El precio debe ser acordado en el chat antes de contratar.");
            return;
        }

        document.getElementById("especialista-seleccionado").textContent =
            `${especialistaSeleccionado.nombre} · ${especialistaSeleccionado.profesion} · ${especialistaSeleccionado.ciudad}`;
        formulario.elements.servicio.value = especialistaSeleccionado.profesion;
        formulario.elements.servicio.dispatchEvent(
            new Event("change", { bubbles: true }),
        );
        formulario.elements.precio.value = conversacionAcordada.precio_acordado;
        formulario.elements.precio.disabled = true;
        document.getElementById("precio-acordado").textContent =
            `Precio acordado en el chat: ${new Intl.NumberFormat("es-CO", {
                style: "currency",
                currency: "COP",
                maximumFractionDigits: 2,
            }).format(conversacionAcordada.precio_acordado)}.`;
        if (conversacionAcordada.contrato_id) {
            mostrarError("Ya existe un contrato para este acuerdo.");
            return;
        }
        document.getElementById("enviar-contratacion").disabled = false;
    } catch (error) {
        console.error(error);
        mostrarError(error.message, true);
    }
    seccion.setAttribute("aria-busy", "false");
}

async function crearContrato(evento) {
    evento.preventDefault();
    if (!perfilCliente || !especialistaSeleccionado) return;

    const formulario = document.getElementById("form-contratacion");
    const boton = document.getElementById("enviar-contratacion");
    const mensaje = document.getElementById("mensaje-contratacion");
    boton.disabled = true;
    mensaje.hidden = true;

    const datos = {
        especialista_id: especialistaSeleccionado.id,
        conversacion_id: conversacionAcordada.id,
        servicio: formulario.elements.servicio.value.trim(),
        precio: Number(formulario.elements.precio.value),
        fecha_acordada: formulario.elements.fecha_acordada.value || null
    };

    try {
        const respuesta = await fetch(API_MIS_CONTRATOS, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(datos)
        });
        const resultado = await leerRespuestaJson(respuesta);
        if (!respuesta.ok) {
            throw new Error(resultado.error || "No se pudo crear el contrato.");
        }
        window.location.href = "/historial-servicios";
    } catch (error) {
        console.error(error);
        mostrarError(error.message);
        boton.disabled = false;
    }
}

function mostrarError(mensaje, permitirReintento = false) {
    const elemento = document.getElementById("mensaje-contratacion");
    elemento.textContent = mensaje;
    elemento.hidden = false;
    document.getElementById("reintentar-contratacion").hidden =
        !permitirReintento;
    document.querySelector(".formulario").setAttribute("aria-busy", "false");
}
