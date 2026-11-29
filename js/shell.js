(() => {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const iconosShell = {
    "i-house": '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-5.999a2 2 0 0 1 2.582 0l7 5.999A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "i-messages-square": '<path d="M14 9a2 2 0 0 1-2 2H6l-4 4V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2z"/><path d="M18 9h2a2 2 0 0 1 2 2v11l-4-4h-6a2 2 0 0 1-2-2v-1"/>',
    "i-user-round": '<circle cx="12" cy="8" r="5"/><path d="M20 21a8 8 0 0 0-16 0"/>',
    "i-chart": '<path d="M12 16v5"/><path d="M16 14v7"/><path d="M20 10v11"/><path d="m22 3-8.646 8.646a.5.5 0 0 1-.708 0L9.354 8.354a.5.5 0 0 0-.707 0L2 15"/><path d="M4 18v3"/><path d="M8 14v7"/>',
    "i-file-text": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h8"/>',
    "i-menu": '<path d="M4 6h16M4 12h16M4 18h16"/>',
    "i-chevron-right": '<path d="m9 18 6-6-6-6"/>',
    "i-chevron-down": '<path d="m6 9 6 6 6-6"/>',
    "i-map-pin": '<path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>',
    "i-bell": '<path d="M10.268 21a2 2 0 0 0 3.464 0"/><path d="M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326"/>',
  };
  const iconosFaltantes = Object.entries(iconosShell)
    .filter(([id]) => !document.getElementById(id));
  if (iconosFaltantes.length) {
    let sprite = document.getElementById("wn-shell-icons");
    if (!sprite) {
      sprite = document.createElementNS(SVG_NS, "svg");
      sprite.id = "wn-shell-icons";
      sprite.setAttribute("width", "0");
      sprite.setAttribute("height", "0");
      sprite.setAttribute("aria-hidden", "true");
      sprite.style.position = "absolute";
      sprite.appendChild(document.createElementNS(SVG_NS, "defs"));
      document.body.prepend(sprite);
    }
    const defs = sprite.querySelector("defs");
    iconosFaltantes.forEach(([id, contenido]) => {
      const simbolo = document.createElementNS(SVG_NS, "symbol");
      simbolo.id = id;
      simbolo.setAttribute("viewBox", "0 0 24 24");
      simbolo.innerHTML = contenido;
      defs.appendChild(simbolo);
    });
  }

  const esPerfil = document.body.dataset.worknetShell === "profile";
  const esResenas = document.body.dataset.worknetShell === "reviews";
  const esPerfilPublico = esPerfil &&
    new URLSearchParams(window.location.search).has("especialista_id");
  const pagina = document.querySelector(esPerfil ? ".page" : ".page-ad-layout__main");
  const disposicion = document.querySelector(esPerfil ? ".layout" : ".page-ad-layout");
  if (!pagina || !disposicion) {
    throw new Error("No se encontró el contenido que necesita la cáscara WorkNet.");
  }

  const seccion = document.body.dataset.worknetSection || "Inicio";
  const idCuenta = esPerfil ? "shell-account-toggle" : "btn-account";
  const idNotificaciones = esPerfil ? "shell-notifications" : "btn-notifications";
  const idSidebar = esResenas ? "sidebar" : "wn-sidebar";
  const idFondoMenu = esResenas ? "fondo-menu" : "shell-backdrop";
  const idMenuMovil = esResenas ? "btn-menu" : "shell-mobile-toggle";
  const cuenta = `
    <section class="wn-shell__account-card" aria-label="Cuenta">
      <div class="wn-shell__avatar avatar avatar--lg">
        <svg class="icon" aria-hidden="true"><use href="#i-user-round"/></svg>
        <img id="cuentaFoto" alt="" hidden>
      </div>
      <div class="wn-shell__profile" data-worknet-session hidden>
        <a class="wn-shell__account-name" id="cuentaNombre" href="/Perfil%20Profesional/Perfil_Profesional.html">Mi cuenta</a>
        <p class="wn-shell__account-detail" id="cuentaProfesion"></p>
        <p class="wn-shell__account-detail">
          <svg class="icon" aria-hidden="true"><use href="#i-map-pin"/></svg>
          <span id="cuentaCiudad"></span>
        </p>
        <p class="wn-shell__account-university" id="cuentaUniversidad" hidden></p>
      </div>
      <div class="wn-shell__guest" data-worknet-guest hidden>
        <p>Explora WorkNet</p>
        <a href="/Perfil%20Profesional/Iniciar_Sesion.html">Iniciar sesión</a>
        <a href="/Perfil%20Profesional/Crear_Perfil.html">Crear perfil</a>
      </div>
    </section>`;
  const indicadorMensajes = '<span class="wn-shell__unread" data-worknet-unread-indicator hidden></span>';
  const inicioActivo = seccion === "Inicio" ? 'aria-current="page"' : "";
  const mensajesActivo = seccion === "Mensajes" ? 'aria-current="page"' : "";
  const serviciosActivo = seccion === "Historial de servicios" ? 'aria-current="page"' : "";
  const perfilActivo = esPerfil && !esPerfilPublico ? 'aria-current="page"' : "";
  const recibosActivo = seccion === "Historial de recibos" ? 'aria-current="page"' : "";
  const reciboActivo = seccion === "Generar recibo" ? 'aria-current="page"' : "";
  const shell = document.createElement("div");
  shell.className = "wn-shell";
  shell.innerHTML = `
    <aside class="wn-shell__sidebar" id="${idSidebar}" aria-label="Navegación lateral">
      <a class="wn-shell__logo" href="/" aria-label="WorkNet, ir al inicio">
        <svg viewBox="0 0 157 105" role="img" aria-label="WorkNet">
          <path class="wn-shell__logo-handle" d="M56 22v-8a5 5 0 0 1 5-5h35a5 5 0 0 1 5 5v8"/>
          <rect x="34" y="22" width="89" height="62" rx="8"/>
          <path class="wn-shell__logo-clasp" d="M34 40h89M73 40v9h11v-9"/>
          <text x="78.5" y="69" font-family="system-ui, sans-serif" font-size="16" font-weight="700" text-anchor="middle">worknet</text>
        </svg>
      </a>

      ${cuenta}

      <nav class="wn-shell__navigation" aria-label="Menú principal">
        <div class="wn-shell__nav-group">
          <a class="wn-shell__nav-link" href="/" ${inicioActivo}>
            <svg aria-hidden="true"><use href="#i-house"/></svg><span>Inicio</span>
          </a>
          <a class="wn-shell__nav-link" href="/mensajes" data-worknet-session hidden ${mensajesActivo}>
            <svg aria-hidden="true"><use href="#i-messages-square"/></svg>
            <span>Mensajes</span>${indicadorMensajes}
          </a>
          <a class="wn-shell__nav-link" href="/Perfil%20Profesional/Perfil_Profesional.html" data-worknet-session hidden ${perfilActivo}>
            <svg aria-hidden="true"><use href="#i-user-round"/></svg><span>Mi perfil</span>
          </a>
        </div>
        <div class="wn-shell__nav-group">
          <p class="wn-shell__nav-label">Actividad</p>
          <a class="wn-shell__nav-link" href="/historial-servicios" data-worknet-session hidden ${serviciosActivo}>
            <svg aria-hidden="true"><use href="#i-chart"/></svg><span>Historial de servicios</span>
          </a>
          <a class="wn-shell__nav-link" href="/historial-contratos" data-worknet-session hidden ${recibosActivo}>
            <svg aria-hidden="true"><use href="#i-file-text"/></svg><span>Historial de recibos</span>
          </a>
          <a class="wn-shell__nav-link" href="/generar-recibo" data-worknet-session hidden ${reciboActivo}>
            <svg aria-hidden="true"><use href="#i-file-text"/></svg><span>Generar recibo</span>
          </a>
        </div>
      </nav>
      <div class="wn-shell__ad" role="group" aria-label="Publicidad"></div>
    </aside>

    <button class="wn-shell__backdrop" id="${idFondoMenu}" type="button" aria-label="Cerrar menú" hidden></button>

    <div class="wn-shell__workspace">
      <header class="wn-shell__topbar">
        <button class="wn-shell__mobile-toggle" id="${idMenuMovil}" type="button" aria-label="Abrir menú" aria-expanded="false" aria-controls="${idSidebar}">
          <svg aria-hidden="true"><use href="#i-menu"/></svg>
        </button>
        <nav class="wn-shell__breadcrumb" aria-label="Ruta de navegación">
          <a href="/">Worknet</a>
          <svg aria-hidden="true"><use href="#i-chevron-right"/></svg>
          <span aria-current="page"></span>
        </nav>
        <div class="wn-shell__top-actions">
          <label class="wn-shell__location">
            <svg aria-hidden="true"><use href="#i-map-pin"/></svg>
            <select id="city-header" aria-label="Ciudad" data-city-select></select>
            <svg aria-hidden="true"><use href="#i-chevron-down"/></svg>
          </label>
          <span class="wn-shell__divider" aria-hidden="true"></span>
          <button class="wn-shell__icon-button" id="${idNotificaciones}" type="button" aria-label="Notificaciones">
            <svg aria-hidden="true"><use href="#i-bell"/></svg>
          </button>
          <div class="wn-shell__account-control">
            <button class="wn-shell__account-toggle" id="${idCuenta}" type="button" aria-label="Menú de cuenta" aria-haspopup="menu" aria-expanded="false" aria-controls="account-menu">
              <span class="wn-shell__avatar wn-shell__avatar--small avatar">
                <svg class="icon" aria-hidden="true"><use href="#i-user-round"/></svg>
              </span>
              <svg aria-hidden="true"><use href="#i-chevron-down"/></svg>
            </button>
            <div class="wn-shell__account-menu" id="account-menu" role="menu" aria-label="Menú de cuenta" hidden>
              <a role="menuitem" href="/Perfil%20Profesional/Perfil_Profesional.html" data-worknet-session hidden>Mi perfil</a>
              <button role="menuitem" type="button" data-worknet-logout hidden>Cerrar sesión</button>
              <a role="menuitem" href="/Perfil%20Profesional/Iniciar_Sesion.html" data-worknet-guest hidden>Iniciar sesión</a>
              <a role="menuitem" href="/Perfil%20Profesional/Crear_Perfil.html" data-worknet-guest hidden>Crear perfil</a>
            </div>
          </div>
        </div>
      </header>
      <div class="wn-shell__main"></div>
    </div>
  `;

  shell.querySelector(".wn-shell__breadcrumb span").textContent = seccion;
  if (esPerfilPublico) {
    document.body.dataset.publicProfile = "true";
    const enlaceVolver = document.querySelector("#public-profile-back");
    const enlaceMensaje = document.querySelector("#public-message-link");
    const specialistId = new URLSearchParams(window.location.search).get("especialista_id");
    if (enlaceVolver) enlaceVolver.hidden = false;
    if (enlaceMensaje) {
      enlaceMensaje.href = `/mensajes?especialista_id=${encodeURIComponent(specialistId)}`;
      enlaceMensaje.hidden = false;
    }
    const confianza = document.querySelector("#public-confidence-card");
    const puntualidad = document.querySelector("#punctuality-card");
    if (confianza) confianza.hidden = false;
    if (puntualidad) puntualidad.hidden = true;
  }
  const paginaPublicidad = disposicion.querySelector(
    esPerfil ? ".ad-sidebar .material-ad__image" : ".ad-rail .material-ad__image",
  );
  if (paginaPublicidad) {
    shell.querySelector(".wn-shell__ad").appendChild(paginaPublicidad);
  }

  if (esPerfil) {
    const ciudad = disposicion.querySelector("#city-header");
    const mensajeError = disposicion.querySelector("#profile-load-error");
    const controlesCompatibles = Array.from(
      disposicion.querySelectorAll("#btn-account, #btn-notifications"),
    );
    const datosPerfilCompatibles = Array.from(
      disposicion.querySelectorAll("#side-avatar, #side-name, #side-role, #side-place, #side-uni, #unread-dot"),
    );
    if (ciudad) shell.querySelector(".wn-shell__location select").replaceWith(ciudad);
    if (mensajeError) shell.querySelector(".wn-shell__main").appendChild(mensajeError);
    const controlesOcultos = document.createElement("div");
    controlesOcultos.hidden = true;
    controlesOcultos.setAttribute("aria-hidden", "true");
    controlesCompatibles.forEach((control) => controlesOcultos.appendChild(control));
    datosPerfilCompatibles.forEach((dato) => controlesOcultos.appendChild(dato));
    shell.appendChild(controlesOcultos);
  }

  shell.querySelector(".wn-shell__main").appendChild(pagina);
  document.body.insertBefore(shell, disposicion);
  disposicion.remove();

  const sidebar = shell.querySelector(`#${idSidebar}`);
  const backdrop = shell.querySelector(`#${idFondoMenu}`);
  const mobileToggle = shell.querySelector(".wn-shell__mobile-toggle");
  const accountToggle = shell.querySelector(`#${idCuenta}`);
  const accountMenu = shell.querySelector("#account-menu");
  const desktopQuery = window.matchMedia("(min-width: 901px)");

  function cerrarMenuCuenta(devolverFoco = false) {
    accountMenu.hidden = true;
    accountToggle.setAttribute("aria-expanded", "false");
    if (devolverFoco) accountToggle.focus();
  }

  function abrirMenuCuenta() {
    accountMenu.hidden = false;
    accountToggle.setAttribute("aria-expanded", "true");
    const primerElemento = accountMenu.querySelector('[role="menuitem"]:not([hidden])');
    if (primerElemento) primerElemento.focus();
  }

  function cerrarSidebar(devolverFoco = false) {
    sidebar.classList.remove("is-open");
    backdrop.hidden = true;
    mobileToggle.setAttribute("aria-expanded", "false");
    document.body.classList.remove("wn-sidebar-open");
    document.querySelector(".wn-shell__workspace").removeAttribute("inert");
    if (devolverFoco) mobileToggle.focus();
  }

  function abrirSidebar() {
    sidebar.classList.add("is-open");
    backdrop.hidden = false;
    mobileToggle.setAttribute("aria-expanded", "true");
    document.body.classList.add("wn-sidebar-open");
    document.querySelector(".wn-shell__workspace").setAttribute("inert", "");
    const primerEnlace = Array.from(sidebar.querySelectorAll("a[href]"))
      .find((enlace) => enlace.getClientRects().length > 0);
    if (primerEnlace) primerEnlace.focus();
  }

  accountToggle.addEventListener("click", () => {
    if (accountMenu.hidden) abrirMenuCuenta();
    else cerrarMenuCuenta();
  });

  accountToggle.addEventListener("keydown", (evento) => {
    if (evento.key === "ArrowDown" && accountMenu.hidden) {
      evento.preventDefault();
      abrirMenuCuenta();
    }
  });

  accountMenu.addEventListener("keydown", (evento) => {
    const opciones = Array.from(accountMenu.querySelectorAll('[role="menuitem"]:not([hidden])'));
    if (!opciones.length) return;
    const actual = opciones.indexOf(document.activeElement);
    if (evento.key === "ArrowDown" || evento.key === "ArrowUp") {
      evento.preventDefault();
      const direccion = evento.key === "ArrowDown" ? 1 : -1;
      opciones[(actual + direccion + opciones.length) % opciones.length].focus();
    } else if (evento.key === "Home" && opciones.length) {
      evento.preventDefault();
      opciones[0].focus();
    } else if (evento.key === "End" && opciones.length) {
      evento.preventDefault();
      opciones[opciones.length - 1].focus();
    }
  });

  mobileToggle.addEventListener("click", () => {
    if (sidebar.classList.contains("is-open")) cerrarSidebar();
    else abrirSidebar();
  });
  backdrop.addEventListener("click", () => cerrarSidebar(true));

  sidebar.addEventListener("keydown", (evento) => {
    if (evento.key !== "Tab" || !sidebar.classList.contains("is-open")) return;
    const elementos = Array.from(sidebar.querySelectorAll('a[href], button:not([disabled])'))
      .filter((elemento) => elemento.getClientRects().length > 0);
    const primero = elementos[0];
    const ultimo = elementos[elementos.length - 1];
    if (evento.shiftKey && document.activeElement === primero) {
      evento.preventDefault();
      ultimo.focus();
    } else if (!evento.shiftKey && document.activeElement === ultimo) {
      evento.preventDefault();
      primero.focus();
    }
  });

  document.addEventListener("pointerdown", (evento) => {
    if (!accountMenu.hidden && !evento.target.closest(".wn-shell__account-control")) {
      cerrarMenuCuenta();
    }
  });

  document.addEventListener("keydown", (evento) => {
    if (evento.key === "Escape") {
      if (!accountMenu.hidden) cerrarMenuCuenta(true);
      if (sidebar.classList.contains("is-open")) cerrarSidebar(true);
    }
  });

  desktopQuery.addEventListener("change", (evento) => {
    if (evento.matches) cerrarSidebar();
  });
})();
