(function configurarNavegacionDeCuenta() {
  "use strict";

  const nav = document.querySelector(".worknet-nav");
  const logoutLinks = document.querySelectorAll("[data-worknet-logout]");
  let cerrandoSesion = false;

  if (nav) {
    nav
      .querySelectorAll('.worknet-nav__links a[data-worknet-session][href="/mensajes"]')
      .forEach((enlace) => {
        if (enlace.querySelector(".worknet-nav__messages-icon")) return;
        const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
        svg.setAttribute("class", "worknet-nav__messages-icon");
        svg.setAttribute("viewBox", "0 0 24 24");
        svg.setAttribute("aria-hidden", "true");
        const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
        path.setAttribute(
          "d",
          "M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.4 8.4 0 0 1 3.8-.9h.5a8.5 8.5 0 0 1 8 8v.5Z",
        );
        svg.appendChild(path);
        enlace.prepend(svg);
      });
  }

  function actualizarTarjetaCuenta(profile) {
    const nombre = document.querySelector("#cuentaNombre");
    const profesion = document.querySelector("#cuentaProfesion");
    const ciudad = document.querySelector("#cuentaCiudad");
    const universidad = document.querySelector("#cuentaUniversidad");
    const saludo = document.querySelector("#user-name");
    const ciudadHeader = document.querySelector("#city-header");
    const grupoCiudadHeader = ciudadHeader?.closest(".wn-shell__location");

    if (nombre) nombre.textContent = profile.name || "Mi cuenta";
    if (profesion) {
      profesion.textContent = profile.profession || "";
      profesion.hidden = !profile.profession;
    }
    if (ciudad) ciudad.textContent = profile.city || "";
    if (ciudadHeader && grupoCiudadHeader) {
      if (profile.city) {
        const existeCiudad = Array.from(ciudadHeader.options).some(
          (opcion) => opcion.value === profile.city,
        );
        if (!existeCiudad) {
          ciudadHeader.add(new Option(profile.city, profile.city));
        }
        ciudadHeader.value = profile.city;
        grupoCiudadHeader.hidden = false;
      } else if (ciudadHeader.options.length === 0) {
        grupoCiudadHeader.hidden = true;
      }
    }
    if (universidad) {
      universidad.textContent = profile.university || "";
      universidad.hidden = !profile.university;
    }
    if (saludo) saludo.textContent = profile.name || "";
    document.querySelectorAll("[data-worknet-unread-indicator]").forEach((indicador) => {
      const hayMensajesSinLeer = Boolean(profile.hasUnreadMessages);
      indicador.hidden = !hayMensajesSinLeer;
      indicador.classList.toggle("is-visible", hayMensajesSinLeer);
    });

    document.querySelectorAll(".wn-shell__avatar").forEach((avatar) => {
      const foto = avatar.querySelector("img");
      const icono = avatar.querySelector("svg");
      if (!foto) return;

      foto.onload = null;
      foto.onerror = null;
      foto.hidden = true;
      if (icono) icono.hidden = false;
      if (!profile.photoUrl) {
        foto.removeAttribute("src");
        foto.alt = "";
        return;
      }

      foto.alt = foto.id === "cuentaFoto" && profile.name
        ? `Foto de ${profile.name}`
        : "";
      foto.onload = () => {
        foto.hidden = false;
        if (icono) icono.hidden = true;
      };
      foto.onerror = () => {
        foto.hidden = true;
        if (icono) icono.hidden = false;
      };
      foto.src = profile.photoUrl;
    });
  }

  function mostrarSesionActiva(activa, profile) {
    if (nav) nav.dataset.sessionState = activa ? "authenticated" : "guest";
    document.documentElement.dataset.sessionState = activa
      ? "authenticated"
      : "guest";
    if (activa && profile) actualizarTarjetaCuenta(profile);
    if (!activa) {
      const ciudadHeader = document.querySelector("#city-header");
      const grupoCiudadHeader = ciudadHeader?.closest(".wn-shell__location");
      if (ciudadHeader && grupoCiudadHeader && ciudadHeader.options.length === 0) {
        grupoCiudadHeader.hidden = true;
      }
    }
    document.querySelectorAll("[data-worknet-guest]").forEach((elemento) => {
      elemento.hidden = activa;
    });
    document
      .querySelectorAll("[data-worknet-session], [data-worknet-logout]")
      .forEach((elemento) => {
        elemento.hidden = !activa;
      });
    document.querySelectorAll("[data-worknet-specialist-reviews]").forEach((enlace) => {
      const especialistaId = profile && profile.specialistId;
      const tienePerfilEspecialista = activa
        && Number.isSafeInteger(especialistaId)
        && especialistaId > 0;
      enlace.hidden = !tienePerfilEspecialista;
      enlace.href = tienePerfilEspecialista
        ? `/resenas?especialista_id=${encodeURIComponent(especialistaId)}`
        : "/resenas";
    });
  }

  async function consultarSesion() {
    try {
      const response = await fetch("/api/me/profile", {
        headers: { Accept: "application/json" },
        credentials: "same-origin",
      });
      if (response.ok) {
        const profile = await response.json();
        mostrarSesionActiva(true, profile);
      } else {
        mostrarSesionActiva(false);
      }
    } catch {
      mostrarSesionActiva(false);
    }
  }

  logoutLinks.forEach((logoutLink) => {
    logoutLink.addEventListener("click", async (event) => {
      event.preventDefault();
      if (cerrandoSesion) return;

      cerrandoSesion = true;
      logoutLink.setAttribute("aria-disabled", "true");
      try {
        const response = await fetch("/api/me/session", {
          method: "DELETE",
          headers: { Accept: "application/json" },
          credentials: "same-origin",
        });
        if (response.status !== 204) {
          let resultado;
          try {
            resultado = await response.json();
          } catch {
            resultado = null;
          }
          throw new Error(
            resultado && typeof resultado.error === "string"
              ? resultado.error
              : "No se pudo cerrar la sesión. Inténtalo de nuevo.",
          );
        }

        window.location.assign("/Perfil%20Profesional/Iniciar_Sesion.html");
      } catch (error) {
        window.alert(error.message);
      } finally {
        cerrandoSesion = false;
        logoutLink.removeAttribute("aria-disabled");
      }
    });
  });

  consultarSesion();
})();
