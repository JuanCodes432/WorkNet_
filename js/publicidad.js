(() => {
  "use strict";

  const CLAVE_SERVICIO = "servicioElegido";
  const CATALOGO = {
    general: [
      {
        titulo: "Impulsa tu próximo proyecto",
        texto: "Encuentra especialistas para avanzar con tus ideas.",
        imagen: "/img/publicidad/anuncio-crecimiento.png",
        enlace: "/especialistas",
        alt: "Anuncio de crecimiento profesional.",
      },
      {
        titulo: "Aprende sobre nuevas inversiones",
        texto: "Explora contenidos de educación financiera.",
        imagen: "/img/publicidad/anuncio-inversiones.png",
        enlace: "/especialistas",
        alt: "Anuncio de educación sobre inversiones.",
      },
    ],
    plomeria: {
      titulo: "Soluciones para tuberías y fugas",
      texto: "Encuentra ayuda para cuidar las instalaciones de tu hogar.",
      imagen: "/img/publicidad/anuncio-plomeria.svg",
      enlace: "/especialistas?category=plomeria",
      alt: "Ilustración de una llave de plomería y una gota de agua.",
    },
    electricidad: {
      titulo: "Conexiones seguras en casa",
      texto: "Encuentra especialistas para instalaciones y reparaciones.",
      imagen: "/img/publicidad/anuncio-electricidad.svg",
      enlace: "/especialistas?category=electricidad",
      alt: "Ilustración de un rayo y una bombilla.",
    },
    tecnologia: {
      titulo: "Soluciones para tus equipos",
      texto: "Encuentra soporte para sistemas, computadores y tecnología.",
      imagen: "/img/publicidad/anuncio-tecnologia.svg",
      enlace: "/especialistas?category=tecnologia",
      alt: "Ilustración de un computador portátil.",
    },
    hogar: {
      titulo: "Tu hogar, en buenas manos",
      texto: "Encuentra apoyo para los proyectos y cuidados de tu vivienda.",
      imagen: "/img/publicidad/anuncio-hogar.svg",
      enlace: "/especialistas?category=hogar",
      alt: "Ilustración de una casa y herramientas.",
    },
  };
  const ALIAS_SERVICIOS = {
    plomeria: ["plomer", "fontan", "tuber", "fuga"],
    electricidad: ["electric", "cable", "lumin", "corrient"],
    tecnologia: ["tecnolog", "software", "sistema", "informat", "comput", "soporte"],
    hogar: ["hogar", "repar", "mantenimiento", "servicio del hogar"],
  };

  function normalizar(texto) {
    return String(texto || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .trim();
  }

  function normalizarServicio(texto) {
    const valor = normalizar(texto);
    if (!valor) return "";
    return Object.entries(ALIAS_SERVICIOS).find(([, alias]) => (
      alias.some((palabra) => valor.includes(palabra))
    ))?.[0] || "";
  }

  function guardarServicio(servicio) {
    if (servicio) sessionStorage.setItem(CLAVE_SERVICIO, servicio);
  }

  function servicioGuardado() {
    return normalizarServicio(sessionStorage.getItem(CLAVE_SERVICIO));
  }

  function mostrarAnuncio(contenedor, servicio) {
    const variantes = servicio ? CATALOGO[servicio] : CATALOGO.general;
    const anuncio = Array.isArray(variantes)
      ? variantes[Math.floor(Math.random() * variantes.length)]
      : variantes || CATALOGO.general[0];
    contenedor.classList.remove("publicidad--sin-imagen");
    const etiqueta = document.createElement("span");
    etiqueta.className = "publicidad__etiqueta";
    etiqueta.textContent = "Publicidad";

    const enlace = document.createElement("a");
    enlace.className = "publicidad__enlace";
    enlace.href = anuncio.enlace;
    enlace.target = "_blank";
    enlace.rel = "sponsored noopener noreferrer";

    const texto = document.createElement("span");
    texto.className = "publicidad__texto";
    const titulo = document.createElement("span");
    titulo.className = "publicidad__titulo";
    titulo.textContent = anuncio.titulo;
    const descripcion = document.createElement("span");
    descripcion.className = "publicidad__descripcion";
    descripcion.textContent = anuncio.texto;
    texto.append(titulo, descripcion);

    const imagen = document.createElement("img");
    imagen.className = "publicidad__imagen";
    imagen.src = anuncio.imagen;
    imagen.alt = anuncio.alt;
    imagen.addEventListener("error", () => {
      imagen.remove();
      contenedor.classList.add("publicidad--sin-imagen");
    }, { once: true });

    enlace.append(texto, imagen);
    contenedor.replaceChildren(etiqueta, enlace);
  }

  function actualizarDesdeValor(contenedor, valor, usarServicioGuardado = false) {
    const servicio = normalizarServicio(valor);
    if (servicio) {
      guardarServicio(servicio);
      mostrarAnuncio(contenedor, servicio);
      return;
    }
    if (normalizar(valor)) {
      mostrarAnuncio(contenedor, "");
      return;
    }
    mostrarAnuncio(
      contenedor,
      usarServicioGuardado ? servicioGuardado() : "",
    );
  }

  function leerServicioUrl() {
    const parametros = new URLSearchParams(window.location.search);
    for (const nombre of ["servicio", "category", "q"]) {
      const valor = parametros.get(nombre);
      if (valor) return { presente: true, valor };
    }
    return { presente: false, valor: "" };
  }

  function actualizarFiltros(contenedor, formulario) {
    const categoria = formulario.elements.category?.value || "";
    const consulta = formulario.elements.q?.value || "";
    actualizarDesdeValor(contenedor, categoria || consulta);
  }

  document.addEventListener("DOMContentLoaded", () => {
    const contenedor = document.querySelector("[data-publicidad]");
    if (!contenedor) return;

    const esPerfil = document.body.dataset.worknetShell === "profile";
    const esPerfilPublico = esPerfil &&
      new URLSearchParams(window.location.search).has("especialista_id");
    if (esPerfil && !esPerfilPublico) {
      contenedor.remove();
      return;
    }

    if (esPerfilPublico) {
      const profesion = document.getElementById("profile-role");
      contenedor.hidden = false;
      actualizarDesdeValor(contenedor, profesion?.textContent);
      if (profesion) {
        const observador = new MutationObserver(() => {
          actualizarDesdeValor(contenedor, profesion.textContent);
        });
        observador.observe(profesion, {
          childList: true,
          characterData: true,
          subtree: true,
        });
      }
      return;
    }

    const parametros = leerServicioUrl();
    if (document.getElementById("search-form")) {
      const busqueda = document.getElementById("search-query");
      actualizarDesdeValor(
        contenedor,
        parametros.presente ? parametros.valor : busqueda.value,
      );
      busqueda.addEventListener("input", () => {
        actualizarDesdeValor(contenedor, busqueda.value);
      });
      document.getElementById("categories").addEventListener("click", (evento) => {
        const enlace = evento.target.closest("a.category");
        if (!enlace) return;
        const categoria = new URL(enlace.href).searchParams.get("category");
        actualizarDesdeValor(contenedor, categoria);
      });
    } else if (document.getElementById("filtros-especialistas")) {
      const formulario = document.getElementById("filtros-especialistas");
      if (parametros.presente) {
        actualizarDesdeValor(contenedor, parametros.valor);
      } else {
        actualizarFiltros(contenedor, formulario);
      }
      formulario.addEventListener("input", () => {
        actualizarFiltros(contenedor, formulario);
      });
      formulario.addEventListener("change", () => {
        actualizarFiltros(contenedor, formulario);
      });
      formulario.addEventListener("submit", () => {
        actualizarFiltros(contenedor, formulario);
      });
    } else {
      const servicio = document.getElementById("servicio");
      if (servicio) {
        actualizarDesdeValor(
          contenedor,
          parametros.presente ? parametros.valor : servicio.value,
          true,
        );
        document.addEventListener("change", (evento) => {
          if (evento.target === servicio) {
            actualizarDesdeValor(contenedor, servicio.value, true);
          }
        });
      } else {
        const servicioRecibo = document.getElementById("R2");
        if (servicioRecibo) {
          actualizarDesdeValor(
            contenedor,
            parametros.presente ? parametros.valor : servicioRecibo.value,
            true,
          );
          servicioRecibo.addEventListener("input", () => {
            actualizarDesdeValor(contenedor, servicioRecibo.value, true);
          });
        } else if (parametros.presente) {
          actualizarDesdeValor(contenedor, parametros.valor);
        } else {
          actualizarDesdeValor(contenedor, "", true);
        }
      }
    }
  });
})();
