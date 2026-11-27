(function configurarNavegacionDeCuenta() {
  "use strict";

  const nav = document.querySelector(".worknet-nav");
  const logoutLink = document.querySelector("[data-worknet-logout]");
  let cerrandoSesion = false;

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

  function mostrarSesionActiva(activa) {
    nav.dataset.sessionState = activa ? "authenticated" : "guest";
    document.documentElement.dataset.sessionState = activa
      ? "authenticated"
      : "guest";
    document.querySelectorAll("[data-worknet-guest]").forEach((elemento) => {
      elemento.hidden = activa;
    });
    document
      .querySelectorAll("[data-worknet-session], [data-worknet-logout]")
      .forEach((elemento) => {
        elemento.hidden = !activa;
      });
  }

  async function consultarSesion() {
    try {
      const response = await fetch("/api/me/profile", {
        headers: { Accept: "application/json" },
        credentials: "same-origin",
      });
      if (response.ok) {
        mostrarSesionActiva(true);
      } else {
        mostrarSesionActiva(false);
      }
    } catch {
      mostrarSesionActiva(false);
    }
  }

  if (logoutLink) {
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
  }

  consultarSesion();
})();
