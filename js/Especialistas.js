const API_ESPECIALISTAS = "/api/especialistas";
const CATEGORIAS = {
    plomeria: ["plomer", "fontan", "tuber", "fuga"],
    electricidad: ["electric", "cable", "instalacion"],
    tecnologia: ["tecnolog", "software", "sistema", "informat", "comput"],
    hogar: ["plomer", "fontan", "tuber", "fuga", "electric", "hogar", "repar"],
};

document.addEventListener("DOMContentLoaded", cargarEspecialistas);

const filtros = document.getElementById("filtros-especialistas");
const entradaBusqueda = document.getElementById("busqueda-especialista");
const filtroCiudad = document.getElementById("filtro-ciudad");
const filtroCategoria = document.getElementById("filtro-categoria");
const botonReintentar = document.getElementById("reintentar-especialistas");

function normalizar(texto) {
    return String(texto || "")
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .toLowerCase()
        .trim();
}

async function cargarEspecialistas() {
    const mensaje = document.getElementById("mensaje");
    const lista = document.getElementById("lista-especialistas");
    const resultados = document.querySelector(".specialist-results");
    mensaje.textContent = "Cargando especialistas...";
    mensaje.setAttribute("role", "status");
    lista.replaceChildren();
    resultados.setAttribute("aria-busy", "true");
    botonReintentar.hidden = true;

    try {
        const parametros = new URLSearchParams(window.location.search);
        const consulta = parametros.get("q") || "";
        const ciudadSeleccionada = parametros.get("city") || "";
        const categoria = parametros.get("category") || "";
        entradaBusqueda.value = consulta;
        filtroCategoria.value = categoria;
        const url = consulta
            ? `${API_ESPECIALISTAS}/match?q=${encodeURIComponent(consulta)}`
            : API_ESPECIALISTAS;
        const respuesta = await fetch(url);
        const especialistas = await respuesta.json();
        if (!respuesta.ok) {
            throw new Error(especialistas.error || "No se pudieron cargar los especialistas.");
        }

        const otrosEspecialistas = especialistas.filter(
            especialista => !especialista.es_mi_perfil
        );
        cargarOpcionesDeCiudad(otrosEspecialistas, ciudadSeleccionada);
        const ciudad = normalizar(ciudadSeleccionada);
        const palabrasCategoria = CATEGORIAS[categoria] || [];
        const filtrados = otrosEspecialistas.filter(especialista => {
            const texto = normalizar([
                especialista.nombre,
                especialista.profesion,
                especialista.descripcion
            ].join(" "));
            return (!ciudad || normalizar(especialista.ciudad).includes(ciudad)) &&
                (!palabrasCategoria.length ||
                    palabrasCategoria.some(palabra => texto.includes(palabra)));
        });

        lista.replaceChildren();
        if (filtrados.length === 0) {
            mensaje.textContent = otrosEspecialistas.length === 0
                ? "No hay especialistas disponibles."
                : "No encontramos especialistas que coincidan con tu búsqueda.";
            resultados.setAttribute("aria-busy", "false");
            return;
        }

        filtrados.forEach(especialista => {
            const tarjeta = document.createElement("article");
            tarjeta.className = "tarjeta-especialista";

            const identidad = document.createElement("div");
            identidad.className = "tarjeta-especialista__identidad";

            const foto = document.createElement("div");
            foto.className = "foto-especialista";
            foto.setAttribute("role", "img");
            foto.setAttribute("aria-label", `Foto de ${especialista.nombre}`);
            const iniciales = String(especialista.nombre || "Especialista")
                .trim()
                .split(/\s+/)
                .slice(0, 2)
                .map(palabra => palabra.charAt(0))
                .join("")
                .toUpperCase();
            const fotoUrl = especialista.foto ||
                (especialista.perfil && especialista.perfil.photoUrl);
            if (fotoUrl) {
                const imagen = document.createElement("img");
                imagen.src = fotoUrl;
                imagen.alt = "";
                imagen.addEventListener("error", () => {
                    foto.textContent = iniciales;
                }, { once: true });
                foto.appendChild(imagen);
            } else {
                foto.textContent = iniciales;
            }

            const identidadTexto = document.createElement("div");
            identidadTexto.className = "tarjeta-especialista__nombre";
            const nombre = document.createElement("h2");
            nombre.textContent = especialista.nombre;

            const profesion = document.createElement("p");
            profesion.className = "tarjeta-especialista__profesion";
            profesion.textContent = especialista.profesion;
            identidadTexto.append(nombre, profesion);
            identidad.append(foto, identidadTexto);

            const ciudad = document.createElement("p");
            ciudad.className = "especialista-ubicacion";
            ciudad.textContent = especialista.ciudad;

            const descripcion = document.createElement("p");
            descripcion.className = "tarjeta-especialista__descripcion";
            descripcion.textContent = especialista.descripcion;

            const verPerfil = document.createElement("a");
            verPerfil.className = "boton-secundario";
            verPerfil.href =
                `/Perfil%20Profesional/Perfil_Profesional.html?especialista_id=${encodeURIComponent(especialista.id)}`;
            verPerfil.textContent = "Ver perfil profesional";

            const acciones = document.createElement("div");
            acciones.className = "acciones-especialista";
            if (especialista.puede_recibir_mensajes) {
                const mensaje = document.createElement("a");
                mensaje.className = "boton-contratar";
                mensaje.href = `/mensajes?especialista_id=${encodeURIComponent(especialista.id)}`;
                mensaje.target = "_blank";
                mensaje.rel = "noopener noreferrer";
                mensaje.setAttribute("aria-label", `Enviar mensaje a ${especialista.nombre}`);
                mensaje.textContent = "Enviar mensaje";
                acciones.append(verPerfil, mensaje);
            } else {
                const mensaje = document.createElement("button");
                mensaje.type = "button";
                mensaje.className = "boton-secundario boton-mensaje--inactivo";
                mensaje.disabled = true;
                mensaje.title = "Este perfil de demostración no tiene una cuenta receptora.";
                mensaje.textContent = "Chat no disponible";
                acciones.append(verPerfil, mensaje);
            }

            tarjeta.append(
                identidad,
                ciudad,
                descripcion,
                acciones,
            );
            lista.appendChild(tarjeta);
        });

        const cantidad = filtrados.length;
        const plural = cantidad === 1 ? "" : "s";
        mensaje.textContent = `${cantidad} especialista${plural} encontrado${plural}.`;
        resultados.setAttribute("aria-busy", "false");
    } catch (error) {
        console.error(error);
        mensaje.textContent = error.message;
        mensaje.setAttribute("role", "alert");
        resultados.setAttribute("aria-busy", "false");
        botonReintentar.hidden = false;
    }
}

function cargarOpcionesDeCiudad(especialistas, ciudadSeleccionada) {
    const ciudades = [...new Set(
        especialistas
            .map(especialista => especialista.ciudad)
            .filter(ciudad => typeof ciudad === "string" && ciudad.trim()),
    )].sort((a, b) => a.localeCompare(b, "es"));
    filtroCiudad.replaceChildren(new Option("Todas las ciudades", ""));
    ciudades.forEach(ciudad => filtroCiudad.add(new Option(ciudad, ciudad)));
    if (ciudadSeleccionada && !ciudades.includes(ciudadSeleccionada)) {
        filtroCiudad.add(new Option(ciudadSeleccionada, ciudadSeleccionada));
    }
    filtroCiudad.value = ciudadSeleccionada;
}

filtros.addEventListener("submit", event => {
    event.preventDefault();
    const parametros = new URLSearchParams();
    const consulta = entradaBusqueda.value.trim();
    if (consulta) parametros.set("q", consulta);
    if (filtroCiudad.value) parametros.set("city", filtroCiudad.value);
    if (filtroCategoria.value) parametros.set("category", filtroCategoria.value);
    const query = parametros.toString();
    window.location.assign(query ? `/especialistas?${query}` : "/especialistas");
});

botonReintentar.addEventListener("click", cargarEspecialistas);
