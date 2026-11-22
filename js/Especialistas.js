const API_ESPECIALISTAS = "/api/especialistas";
const CATEGORIAS = {
    plomeria: ["plomer", "fontan", "tuber", "fuga"],
    electricidad: ["electric", "cable", "instalacion"],
    tecnologia: ["tecnolog", "software", "sistema", "informat", "comput"],
    hogar: ["plomer", "fontan", "tuber", "fuga", "electric", "hogar", "repar"],
};

document.addEventListener("DOMContentLoaded", cargarEspecialistas);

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

    try {
        const parametros = new URLSearchParams(window.location.search);
        const consulta = parametros.get("q");
        const url = consulta
            ? `${API_ESPECIALISTAS}/match?q=${encodeURIComponent(consulta)}`
            : API_ESPECIALISTAS;
        const respuesta = await fetch(url);
        const especialistas = await respuesta.json();
        if (!respuesta.ok) {
            throw new Error(especialistas.error || "No se pudieron cargar los especialistas.");
        }

        const ciudad = normalizar(parametros.get("city"));
        const categoria = parametros.get("category");
        const palabrasCategoria = CATEGORIAS[categoria] || [];
        const filtrados = especialistas.filter(especialista => {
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
            mensaje.textContent = especialistas.length === 0
                ? "No hay especialistas disponibles."
                : "No encontramos especialistas que coincidan con tu búsqueda.";
            return;
        }

        filtrados.forEach(especialista => {
            const tarjeta = document.createElement("article");
            tarjeta.className = "tarjeta-especialista";

            const nombre = document.createElement("h2");
            nombre.textContent = especialista.nombre;

            const profesion = document.createElement("p");
            profesion.textContent = especialista.profesion;

            const ciudad = document.createElement("p");
            ciudad.textContent = especialista.ciudad;

            const descripcion = document.createElement("p");
            descripcion.textContent = especialista.descripcion;

            const verPerfil = document.createElement("a");
            verPerfil.className = "boton-secundario";
            verPerfil.href =
                `/Perfil%20Profesional/Perfil_Profesional.html?especialista_id=${encodeURIComponent(especialista.id)}`;
            verPerfil.textContent = "Ver perfil profesional";

            const contratar = document.createElement("a");
            contratar.className = "boton-contratar";
            contratar.href = `/contratar?especialista_id=${encodeURIComponent(especialista.id)}`;
            contratar.textContent = "Contratar";

            const acciones = document.createElement("div");
            acciones.className = "acciones-especialista";
            acciones.append(verPerfil, contratar);

            tarjeta.append(
                nombre,
                profesion,
                ciudad,
                descripcion,
                acciones,
            );
            lista.appendChild(tarjeta);
        });

        const cantidad = filtrados.length;
        const plural = cantidad === 1 ? "" : "s";
        mensaje.textContent = `${cantidad} especialista${plural} encontrado${plural}.`;
    } catch (error) {
        console.error(error);
        mensaje.textContent = error.message;
    }
}
