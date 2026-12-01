
const CONFIG = {
  DEFAULT_CITY: 'Popayán, Cauca',
  CITY_STORAGE_KEY: 'worknet:city',
  SESSION_EXPIRY_KEY: 'worknet:session-expires',
  ACCOUNT_DELETED_PAGE: '/Cuenta%20Eliminada/cuenta_eliminada.html',
  PAGES: {
    home: '/',
    messages: '/mensajes',
    editProfile: '/Perfil%20Profesional/Perfil_Profesional.html',
  },
};

/* Datos de ejemplo: se usan solo si el backend no responde */
const FALLBACK = {
  profile: {
    accountType: 'specialist',
    name: '',
    profession: '',
    city: '',
    university: '',
    photoUrl: '',
    coverEyebrow: '',
    coverTitle: '',
    about: [],
    interests: [],
    education: [],
    experience: [],
    activity: [],
    punctuality: { onTime: 0, total: 0 },
    hasUnreadMessages: false,
    shareUrl: '',
  },
  cities: [
    { id: 'popayan', name: 'Popayán, Cauca' },
    { id: 'cali', name: 'Cali, Valle del Cauca' },
    { id: 'bogota', name: 'Bogotá, D.C.' },
    { id: 'medellin', name: 'Medellín, Antioquia' },
  ],
};

/* ---------- Utilidades ---------- */

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

function esc(value) {
  return String(value ?? '').replace(/[&<>"']/g, (ch) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  }[ch]));
}

/* Solo aceptamos URLs http(s) o rutas relativas para las fotos */
function safeUrl(url) {
  const value = String(url ?? '').trim();
  if (!value) return '';
  if (/^(https?:)?\/\//i.test(value) || !/^[a-z][a-z0-9+.-]*:/i.test(value)) return value;
  return '';
}

function icon(name, size) {
  const cls = size ? ` icon--${size}` : '';
  return `<svg class="icon${cls}" aria-hidden="true"><use href="#i-${esc(name)}"/></svg>`;
}

function readStoredCity() {
  try { return localStorage.getItem(CONFIG.CITY_STORAGE_KEY); } catch { return null; }
}
function storeCity(city) {
  try { localStorage.setItem(CONFIG.CITY_STORAGE_KEY, city); } catch { /* sin almacenamiento */ }
}

function saveSessionHint() {
  try {
    localStorage.setItem(
      CONFIG.SESSION_EXPIRY_KEY,
      String(Date.now() + 7 * 24 * 60 * 60 * 1000),
    );
  } catch {
    // The signed cookie remains the source of truth for the API.
  }
}

function clearSessionHint() {
  try { localStorage.removeItem(CONFIG.SESSION_EXPIRY_KEY); } catch { /* sin almacenamiento */ }
}

/* "Popayán, Cauca" → "Popayán · Cauca" (formato del menú lateral) */
function placeForSidebar(city) {
  return String(city ?? '').replace(/\s*,\s*/, ' · ');
}

const Api = window.WorkNetApi;

/* ==========================================================================
   Render
   ========================================================================== */

const state = {
  city: CONFIG.DEFAULT_CITY,
  profile: FALLBACK.profile,
  authenticated: false,
  accountType: 'guest',
  authMode: 'login',
};
let reviewLoadId = 0;
let selectedProfilePhoto = null;
let profilePhotoPreviewUrl = '';

function setText(selector, value) {
  const el = $(selector);
  if (el) el.textContent = value ?? '';
}

/* Pone la foto si existe; si no, deja el ícono de persona del diseño */
function setAvatar(selector, photoUrl, alt) {
  const container = $(selector);
  if (!container) return;

  const iconoPersona = container.querySelector('svg');
  container.querySelectorAll('img').forEach((img) => img.remove());
  const url = safeUrl(photoUrl);
  if (!url) {
    iconoPersona?.removeAttribute('hidden');
    return;
  }

  const img = document.createElement('img');
  img.src = url;
  img.alt = alt;
  img.addEventListener('error', () => {
    if (!img.isConnected) return;
    img.remove();
    iconoPersona?.removeAttribute('hidden');
  }, { once: true });
  iconoPersona?.setAttribute('hidden', '');
  container.appendChild(img);
}

function clearProfilePhotoSelection() {
  if (profilePhotoPreviewUrl) URL.revokeObjectURL(profilePhotoPreviewUrl);
  profilePhotoPreviewUrl = '';
  selectedProfilePhoto = null;
  $('#profile-photo-input').value = '';
  $('#profile-photo-input').removeAttribute('aria-invalid');
  $('#profile-photo-error').textContent = '';
  $('#profile-photo-error').hidden = true;
}

function previewProfilePhoto() {
  const input = $('#profile-photo-input');
  const error = $('#profile-photo-error');
  const file = input.files[0];
  error.textContent = '';
  error.hidden = true;
  input.removeAttribute('aria-invalid');

  if (!file) return;
  if (file.size > 5 * 1024 * 1024) {
    error.textContent = 'La foto debe pesar 5 MB o menos.';
  } else if (file.type && !['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    error.textContent = 'Selecciona una imagen JPG, PNG o WebP.';
  }
  if (error.textContent) {
    const mensajeError = error.textContent;
    clearProfilePhotoSelection();
    setAvatar('#profile-avatar', state.profile.photoUrl, `Foto de ${state.profile.name}`);
    input.value = '';
    input.setAttribute('aria-invalid', 'true');
    error.textContent = mensajeError;
    error.hidden = false;
    return;
  }

  if (profilePhotoPreviewUrl) URL.revokeObjectURL(profilePhotoPreviewUrl);
  selectedProfilePhoto = file;
  profilePhotoPreviewUrl = URL.createObjectURL(file);
  const avatar = $('#profile-avatar');
  const icon = avatar.querySelector('svg');
  avatar.querySelectorAll('img').forEach((img) => img.remove());
  const image = document.createElement('img');
  image.src = profilePhotoPreviewUrl;
  image.alt = `Vista previa de la foto de ${state.profile.name}`;
  icon?.setAttribute('hidden', '');
  avatar.appendChild(image);
}

function renderProfile(profile) {
  const p = { ...FALLBACK.profile, ...profile };
  state.profile = p;
  const specialistId = Number(p.specialistId);
  const hasSpecialistProfile = p.accountType === 'specialist' &&
    Number.isSafeInteger(specialistId) && specialistId > 0;

  document.title = `${p.name} · Perfil profesional · Worknet`;
  if (document.body.dataset.publicProfile === 'true') {
    setText('.page__title p', `Conoce a ${p.name} y encuentra la ayuda que necesitas.`);
    setText('#about-title', `Acerca de ${p.name}`);
  }

  // Menú lateral
  setText('#side-name', p.name);
  setText('#side-role', p.profession);
  $('#side-role').hidden = !p.profession;
  setText('#side-place', placeForSidebar(p.city));
  setText('#side-uni', p.university);
  $('#side-uni').hidden = !p.university;
  $('#unread-dot').classList.toggle('is-visible', Boolean(p.hasUnreadMessages));
  setAvatar('#side-avatar', p.photoUrl, '');

  // Portada e identidad
  setText('#cover-eyebrow', p.coverEyebrow);
  setText('#cover-title', p.coverTitle);
  setText('#profile-name', p.name);
  setText('#profile-role', p.profession);
  $('#profile-role').hidden = !p.profession;
  setText('#profile-city', p.city);
  setText('#profile-university', p.university);
  $('#university-fact').hidden = !p.university;
  setAvatar('#profile-avatar', p.photoUrl, `Foto de ${p.name}`);

  // Acerca de mí
  const about = Array.isArray(p.about) ? p.about : [String(p.about || '')];
  $('#about-text').innerHTML = about
    .filter(Boolean)
    .map((paragraph) => `<p>${esc(paragraph)}</p>`)
    .join('');

  // Áreas de interés
  $('#interests').innerHTML = (p.interests || [])
    .map((item) => `<li>${esc(item)}</li>`)
    .join('');

  // Formación académica
  const education = Array.isArray(p.education) ? p.education : [];
  $('#education-card').hidden =
    document.body.dataset.publicProfile === 'true' && education.length === 0;
  $('#education').innerHTML = education.length
    ? education
    .map((e) => `
      <li class="study">
        <span class="study__icon">${icon('graduation-cap', 26)}</span>
        <div class="study__text">
          <p class="study__program">${esc(e.program)}</p>
          <p class="study__school">${esc(e.institution)}</p>
          <p class="study__place">${esc(e.place)}</p>
        </div>
      </li>`)
      .join('')
    : '<li><p class="study__place">Aún no hay formación académica registrada.</p></li>';

  // Puntualidad
  const { onTime, total } = p.punctuality || {};
  setText('#punct-value', total ? `${onTime} de ${total}` : '—');

  renderExperience(p.experience);
  renderActivity(p.activity);

  $('#tab-reviews').hidden = !hasSpecialistProfile;
  $('#all-profile-reviews').hidden = !hasSpecialistProfile;
  $('#profile-review-cta').hidden =
    !hasSpecialistProfile || state.accountType === 'specialist';
  if (hasSpecialistProfile) {
    const urlResenas = `/resenas?especialista_id=${specialistId}`;
    $('#all-profile-reviews').href = urlResenas;
    $('#all-profile-reviews').textContent = state.accountType === 'client'
      ? 'Ver reseñas y editar las mías'
      : 'Ver todas las reseñas';
    $('#profile-review-cta').href = `${urlResenas}#form-resena`;
    $('#profile-review-cta').textContent = state.accountType === 'client'
      ? 'Dejar una reseña'
      : 'Inicia sesión para dejar una reseña';
    cargarResenasPerfil(specialistId);
  } else {
    reviewLoadId += 1;
    $('#panel-reviews').hidden = true;
    setReviewsSummary('Las reseñas solo están disponibles en perfiles profesionales.');
    $('#profile-reviews').replaceChildren();
    if ($('.tab.is-active')?.dataset.tab === 'reviews') selectTab('general');
  }
}

function setReviewsSummary(message) {
  $$('[data-review-summary]').forEach((element) => {
    element.textContent = message;
  });
}

async function cargarResenasPerfil(specialistId) {
  const loadId = ++reviewLoadId;
  const list = $('#profile-reviews');
  setReviewsSummary('Cargando reseñas...');
  list.replaceChildren();

  try {
    const response = await fetch(
      `/api/resenas?especialista_id=${encodeURIComponent(specialistId)}`,
      { headers: { Accept: 'application/json' } },
    );
    const reviews = await response.json();
    if (!response.ok) {
      throw new Error(reviews.error || 'No se pudieron cargar las reseñas.');
    }
    if (!Array.isArray(reviews)) {
      throw new Error('El servidor devolvió una lista de reseñas no válida.');
    }
    if (loadId !== reviewLoadId) return;

    const total = reviews.length;
    const average = total
      ? reviews.reduce((sum, review) => sum + Number(review.calificacion || 0), 0) / total
      : 0;
    const resumen = total
      ? `${average.toFixed(1)}/5 · ${total} ${total === 1 ? 'reseña' : 'reseñas'}`
      : 'Aún no hay reseñas para este especialista.';
    setReviewsSummary(resumen);
    $('#tab-reviews').textContent = total ? `Reseñas (${total})` : 'Reseñas';

    if (!total) {
      list.textContent = 'Cuando clientes compartan su experiencia, aparecerá aquí.';
      return;
    }

    list.replaceChildren(...reviews.slice(0, 5).map((review) => {
      const article = document.createElement('article');
      article.className = 'profile-review';
      const heading = document.createElement('div');
      heading.className = 'profile-review__heading';
      const author = document.createElement('strong');
      author.textContent = review.cliente || 'Cliente';
      const rating = document.createElement('span');
      rating.className = 'profile-review__rating';
      const score = Math.max(0, Math.min(5, Math.round(Number(review.calificacion) || 0)));
      rating.textContent = `${'★'.repeat(score)}${'☆'.repeat(5 - score)} ${score}/5`;
      heading.append(author, rating);
      const comment = document.createElement('p');
      comment.textContent = review.comentario || '';
      article.append(heading, comment);
      if (review.fecha) {
        const date = document.createElement('time');
        date.className = 'profile-review__date';
        date.textContent = review.fecha;
        date.dateTime = review.fecha;
        article.append(date);
      }
      return article;
    }));
  } catch (error) {
    if (loadId !== reviewLoadId) return;
    console.error('[Worknet] No se pudieron cargar las reseñas:', error);
    setReviewsSummary('No se pudieron cargar las reseñas.');
    $('#tab-reviews').textContent = 'Reseñas';
    list.textContent = 'Inténtalo de nuevo más tarde.';
  }
}

function renderExperience(items) {
  const box = $('#experience-list');
  if (!Array.isArray(items) || items.length === 0) return;
  box.classList.remove('card--empty');
  box.innerHTML = `
    <h2>Experiencia</h2>
    <ul class="studies">
      ${items.map((x) => `
        <li class="study">
          <span class="study__icon">${icon('code-xml', 26)}</span>
          <div class="study__text">
            <p class="study__program">${esc(x.role)}</p>
            <p class="study__school">${esc(x.company)}${x.period ? ` · ${esc(x.period)}` : ''}</p>
            ${x.description ? `<p class="study__place">${esc(x.description)}</p>` : ''}
          </div>
        </li>`).join('')}
    </ul>`;
}

function renderActivity(items) {
  const box = $('#activity-list');
  if (!Array.isArray(items) || items.length === 0) return;
  box.classList.remove('card--empty');
  box.innerHTML = `
    <h2>Actividad reciente</h2>
    <ul class="studies">
      ${items.map((x) => `
        <li class="study">
          <span class="study__icon">${icon('calendar-check', 26)}</span>
          <div class="study__text">
            <p class="study__program">${esc(x.title)}</p>
            ${x.date ? `<p class="study__school">${esc(x.date)}</p>` : ''}
            ${x.description ? `<p class="study__place">${esc(x.description)}</p>` : ''}
          </div>
        </li>`).join('')}
    </ul>`;
}

function renderCities(cities) {
  const list = Array.isArray(cities) && cities.length ? cities : FALLBACK.cities;
  const names = list.map((c) => c.name);
  if (!names.includes(state.city)) names.unshift(state.city);

  const select = $('#city-header');
  select.innerHTML = names
    .map((name) => `<option value="${esc(name)}">${esc(name)}</option>`)
    .join('');
  select.value = state.city;
}

/* Enlaces de navegación: se toman de CONFIG.PAGES (un solo lugar para cambiarlos) */
function applyPageLinks() {
  $$('[data-page]').forEach((el) => {
    const target = CONFIG.PAGES[el.dataset.page];
    if (target) el.setAttribute('href', target);
  });
}

/* ==========================================================================
   Interacciones
   ========================================================================== */

let toastTimer;
function showToast(message) {
  const toast = $('#toast');
  toast.textContent = message;
  toast.classList.add('is-visible');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove('is-visible'), 2600);
}

function setAuthMode(mode) {
  state.authMode = mode;
  const creating = mode === 'create';
  $('#registration-fields').hidden = !creating;
  ['#auth-name', '#auth-city'].forEach((selector) => {
    $(selector).required = creating;
  });
  $('#auth-account-type').required = creating;
  actualizarCamposDeRegistro();
  $('#auth-password').autocomplete = creating ? 'new-password' : 'current-password';
  $('#btn-auth-submit').textContent = creating ? 'Crear cuenta' : 'Iniciar sesión';
  $('[data-auth-mode="login"]').classList.toggle('is-active', !creating);
  $('[data-auth-mode="create"]').classList.toggle('is-active', creating);
  $('#auth-error').hidden = true;
}

function actualizarCamposDeRegistro() {
  const esEspecialista = $('#auth-account-type').value === 'specialist';
  $('#auth-profession-field').hidden = !esEspecialista;
  $('#auth-university-field').hidden = !esEspecialista;
  $('#auth-profession').required = state.authMode === 'create' && esEspecialista;
}

function openAccountDialog(mode = 'login') {
  const dialog = $('#account-dialog');
  setAuthMode(mode);
  dialog.classList.toggle('is-authenticated', state.authenticated);
  $('#btn-logout').hidden = !state.authenticated;
  $('#btn-auth-submit').hidden = state.authenticated;
  $('.account-form__modes').hidden = state.authenticated;
  $$('.account-form__field').forEach((field) => {
    if (!['auth-profession-field', 'auth-university-field'].includes(field.id)) {
      field.hidden = state.authenticated;
    }
  });
  actualizarCamposDeRegistro();
  if (!dialog.open) dialog.showModal();
}

function closeAccountDialog() {
  $('#account-dialog').close();
}

async function submitAccountForm(event) {
  event.preventDefault();
  const submitButton = $('#btn-auth-submit');
  const errorMessage = $('#auth-error');
  submitButton.disabled = true;
  errorMessage.hidden = true;

  try {
    const email = $('#auth-email').value.trim();
    const password = $('#auth-password').value;
    const profile = state.authMode === 'create'
      ? {
          ...FALLBACK.profile,
          accountType: $('#auth-account-type').value,
          name: $('#auth-name').value.trim(),
          profession: $('#auth-account-type').value === 'specialist'
            ? $('#auth-profession').value.trim()
            : '',
          city: $('#auth-city').value.trim(),
          university: $('#auth-account-type').value === 'specialist'
            ? $('#auth-university').value.trim()
            : '',
          coverEyebrow: '',
          coverTitle: '',
          about: [],
          interests: [],
          education: [],
          experience: [],
          activity: [],
        }
      : await Api.login(email, password);
    const authenticatedProfile = state.authMode === 'create'
      ? await Api.createAccount(email, password, profile)
      : profile;

    saveSessionHint();
    state.authenticated = true;
    renderProfile(authenticatedProfile);
    closeAccountDialog();
    showToast(state.authMode === 'create' ? 'Cuenta creada' : 'Sesión iniciada');
  } catch (error) {
    console.error('[Worknet] No se pudo acceder a la cuenta:', error);
    errorMessage.textContent = error.message.startsWith('HTTP ')
      ? error.message === 'HTTP 409'
        ? 'Ya existe una cuenta con ese correo electrónico.'
        : error.message === 'HTTP 401'
          ? 'Correo o contraseña incorrectos.'
          : 'No se pudo completar la solicitud.'
      : 'No se pudo conectar con el servidor. Comprueba que esté iniciado.';
    errorMessage.hidden = false;
  } finally {
    submitButton.disabled = false;
  }
}

async function logout() {
  const button = $('#btn-logout');
  button.disabled = true;
  try {
    await Api.logout();
    clearSessionHint();
    state.authenticated = false;
    renderProfile(FALLBACK.profile);
    closeAccountDialog();
    showToast('Sesión cerrada');
  } catch (error) {
    console.error('[Worknet] No se pudo cerrar la sesión:', error);
    $('#auth-error').textContent = 'No se pudo cerrar la sesión. Inténtalo de nuevo.';
    $('#auth-error').hidden = false;
  } finally {
    button.disabled = false;
  }
}

function addProfileField(container, key, label, value, multiline = false) {
  const field = document.createElement(multiline ? 'textarea' : 'input');
  field.className = `profile-field${multiline ? ' profile-field--multiline' : ''}`;
  field.setAttribute('aria-label', label);
  field.dataset.profileField = key;
  field.value = value ?? '';
  container.replaceChildren(field);
}

function setProfileEditing(editing) {
  $('#btn-edit-profile').hidden = editing;
  $('#btn-cancel-edit').hidden = !editing;
  $('#btn-save-profile').hidden = !editing;
  $('#profile-photo-edit').hidden = !editing;
  $('#profile-photo-hint').hidden = !editing;
  if (!editing) {
    clearProfilePhotoSelection();
    renderProfile(state.profile);
    return;
  }

  clearProfilePhotoSelection();
  const fields = [
    ['#cover-eyebrow', 'coverEyebrow', 'Texto superior de portada'],
    ['#cover-title', 'coverTitle', 'Título de portada'],
    ['#profile-name', 'name', 'Nombre'],
    ['#profile-role', 'profession', 'Profesión'],
    ['#profile-city', 'city', 'Ciudad'],
    ['#profile-university', 'university', 'Universidad'],
  ];
  fields.forEach(([selector, key, label]) => {
    const element = $(selector);
    addProfileField(element, key, label, state.profile[key]);
  });

  addProfileField(
    $('#about-text'),
    'about',
    'Acerca de mí',
    (Array.isArray(state.profile.about) ? state.profile.about : [state.profile.about]).join('\n\n'),
    true,
  );
  addProfileField(
    $('#interests'),
    'interests',
    'Áreas de interés (una por línea)',
    (state.profile.interests || []).join('\n'),
    true,
  );

  $('#education').querySelectorAll('.study').forEach((study, index) => {
    const education = state.profile.education[index] || {};
    const text = study.querySelector('.study__text');
    text.replaceChildren();
    [
      ['program', 'Programa'],
      ['institution', 'Institución'],
      ['place', 'Lugar'],
    ].forEach(([key, label]) => {
      const field = document.createElement('input');
      field.className = 'profile-field';
      field.setAttribute('aria-label', `${label} de formación ${index + 1}`);
      field.dataset.profileField = `education.${index}.${key}`;
      field.value = education[key] || '';
      text.appendChild(field);
    });
  });
}

function profileFromEditor() {
  const value = (key) => $(`[data-profile-field="${key}"]`).value.trim();
  const name = value('name');
  const profession = value('profession');
  const city = value('city');
  const university = value('university');
  if (
    !name ||
    !city ||
    (state.profile.accountType === 'specialist' && !profession)
  ) {
    throw new Error('Completa los datos obligatorios del perfil.');
  }

  return {
    ...state.profile,
    coverEyebrow: value('coverEyebrow'),
    coverTitle: value('coverTitle'),
    name,
    profession,
    city,
    university,
    about: value('about').split(/\n\s*\n/).map((paragraph) => paragraph.trim()).filter(Boolean),
    interests: value('interests').split('\n').map((interest) => interest.trim()).filter(Boolean),
    education: (state.profile.education || []).map((education, index) => ({
      ...education,
      program: value(`education.${index}.program`),
      institution: value(`education.${index}.institution`),
      place: value(`education.${index}.place`),
    })),
  };
}

async function saveProfile() {
  const button = $('#btn-save-profile');
  button.disabled = true;
  try {
    const profile = profileFromEditor();
    const savedProfile = await Api.saveProfile(profile, selectedProfilePhoto);
    renderProfile(savedProfile || profile);
    setProfileEditing(false);
    showToast('Perfil actualizado');
  } catch (error) {
    console.error('[Worknet] No se pudo guardar el perfil:', error);
    showToast(error.message === 'Completa nombre, profesión, ciudad y universidad.'
      ? error.message
      : 'No se pudo guardar el perfil. Inténtalo de nuevo.');
  } finally {
    button.disabled = false;
  }
}

async function deleteAccount() {
  if (!window.confirm('¿Seguro que quieres eliminar tu cuenta? Esta acción es permanente y no se puede deshacer.')) return;

  const button = $('#btn-delete-account');
  button.disabled = true;
  try {
    await Api.deleteAccount();
    clearSessionHint();
    window.location.assign(CONFIG.ACCOUNT_DELETED_PAGE);
  } catch (error) {
    console.error('[Worknet] No se pudo eliminar la cuenta:', error);
    showToast('No se pudo eliminar la cuenta. Inténtalo de nuevo.');
  } finally {
    button.disabled = false;
  }
}

async function shareProfile() {
  const { name, profession, shareUrl } = state.profile;
  const url = shareUrl || window.location.href;

  if (navigator.share) {
    try {
      await navigator.share({ title: `${name} · Worknet`, text: profession, url });
      return;
    } catch (error) {
      if (error.name === 'AbortError') return; // la persona canceló
    }
  }

  try {
    await navigator.clipboard.writeText(url);
    showToast('Enlace del perfil copiado');
  } catch {
    showToast('No se pudo copiar el enlace');
  }
}

function selectTab(name, { focus = false } = {}) {
  const destination = $$('[role="tab"]').find((tab) => tab.dataset.tab === name);
  if (!destination || destination.hidden) return;

  $$('[role="tab"]').forEach((tab) => {
    const active = tab.dataset.tab === name;
    tab.classList.toggle('is-active', active);
    tab.setAttribute('aria-selected', String(active));
    tab.tabIndex = active ? 0 : -1;
    if (active && focus) tab.focus();
  });
  $$('[role="tabpanel"]').forEach((panel) => {
    panel.hidden = panel.id !== `panel-${name}`;
  });
}

function bindEvents() {
  /* Pestañas (clic y flechas del teclado) */
  const tabs = $$('[role="tab"]');
  tabs.forEach((tab) => {
    tab.addEventListener('click', () => selectTab(tab.dataset.tab));
    tab.addEventListener('keydown', (event) => {
      const keys = { ArrowRight: 1, ArrowLeft: -1 };
      const availableTabs = tabs.filter((item) => !item.hidden);
      const currentIndex = availableTabs.indexOf(tab);
      if (event.key === 'Home') { event.preventDefault(); selectTab(availableTabs[0].dataset.tab, { focus: true }); }
      else if (event.key === 'End') { event.preventDefault(); selectTab(availableTabs.at(-1).dataset.tab, { focus: true }); }
      else if (keys[event.key]) {
        event.preventDefault();
        const next = availableTabs[
          (currentIndex + keys[event.key] + availableTabs.length) % availableTabs.length
        ];
        selectTab(next.dataset.tab, { focus: true });
      }
    });
  });

  $('#btn-share').addEventListener('click', shareProfile);
  $('#btn-edit-profile').addEventListener('click', () => {
    if (state.authenticated) setProfileEditing(true);
    else openAccountDialog('login');
  });
  $('#btn-cancel-edit').addEventListener('click', () => setProfileEditing(false));
  $('#btn-save-profile').addEventListener('click', saveProfile);
  $('#profile-photo-edit').addEventListener('click', () => $('#profile-photo-input').click());
  $('#profile-photo-input').addEventListener('change', previewProfilePhoto);
  $('#btn-delete-account').addEventListener('click', () => {
    if (state.authenticated) deleteAccount();
    else openAccountDialog('login');
  });
  $('#btn-account').addEventListener('click', () => openAccountDialog());
  $('#btn-close-account').addEventListener('click', closeAccountDialog);
  $('#account-form').addEventListener('submit', submitAccountForm);
  $('#auth-account-type').addEventListener('change', actualizarCamposDeRegistro);
  $$('[data-auth-mode]').forEach((button) => {
    button.addEventListener('click', () => setAuthMode(button.dataset.authMode));
  });
  $('#btn-logout').addEventListener('click', logout);
  $('#account-dialog').addEventListener('click', (event) => {
    if (event.target === $('#account-dialog')) closeAccountDialog();
  });

  /* Cambio de ciudad de la barra superior */
  $('#city-header').addEventListener('change', (event) => {
    state.city = event.target.value;
    storeCity(state.city);
  });

  /* Si el logo no carga, se muestra el texto "worknet" como respaldo */
  const useLogoFallback = (img) => {
    const logo = img.closest('.logo');
    if (!logo) return;
    img.classList.add('is-broken');
    logo.classList.add('is-fallback');
  };
  document.addEventListener('error', (event) => {
    if (event.target instanceof HTMLImageElement) useLogoFallback(event.target);
  }, true);
  // El error puede haber ocurrido antes de que cargara este script
  $$('.logo img').forEach((img) => {
    if (img.complete && img.naturalWidth === 0) useLogoFallback(img);
  });

  /* Botones de la barra superior: listos para conectar */
  $('#btn-notifications').addEventListener('click', () => {
    // TODO: abrir panel de notificaciones (GET /api/notifications)
  });
}

/* ==========================================================================
   Inicio
   ========================================================================== */

function configurarPerfilPublico() {
  $('#btn-edit-profile').hidden = true;
  $('#btn-cancel-edit').hidden = true;
  $('#btn-save-profile').hidden = true;
  $('#btn-delete-account').closest('.account-danger').hidden = true;
  $('#btn-account').hidden = true;
  $('#btn-notifications').hidden = true;
}

function mostrarErrorPerfilPublico(message, permitirReintento = false) {
  $('#profile-content').hidden = true;
  const error = $('#profile-load-error');
  error.replaceChildren(document.createTextNode(message));
  if (permitirReintento) {
    const reintentar = document.createElement('button');
    reintentar.type = 'button';
    reintentar.className = 'wn-button wn-button--secondary';
    reintentar.textContent = 'Reintentar';
    reintentar.addEventListener('click', () => window.location.reload());
    error.append(document.createElement('br'), reintentar);
  }
  error.hidden = false;
}

async function cargarPerfilPublico(id) {
  configurarPerfilPublico();
  const specialistId = Number(id);
  if (!Number.isSafeInteger(specialistId) || specialistId <= 0) {
    mostrarErrorPerfilPublico('El enlace del perfil profesional no es válido.');
    return;
  }

  const [profileResult, citiesResult, viewerResult] = await Promise.all([
    Api.getSpecialistProfile(specialistId)
      .then((profile) => ({ profile }))
      .catch((error) => ({ error })),
    Api.getCities()
      .then((cities) => ({ cities }))
      .catch((error) => ({ error })),
    Api.getProfile()
      .then((profile) => ({ profile }))
      .catch((error) => ({ error })),
  ]);
  state.accountType = viewerResult.profile?.accountType || 'guest';
  state.authenticated = Boolean(viewerResult.profile);
  if (viewerResult.error && viewerResult.error.message !== 'HTTP 401') {
    console.error('[Worknet] No se pudo comprobar la cuenta actual:', viewerResult.error);
  }
  const cities = citiesResult.cities || FALLBACK.cities;
  if (citiesResult.error) {
    console.error('[Worknet] No se pudieron cargar las ciudades:', citiesResult.error);
  }
  renderCities(cities);

  if (profileResult.error) {
    console.error('[Worknet] No se pudo cargar el perfil profesional:', profileResult.error);
    mostrarErrorPerfilPublico(
      profileResult.error.message === 'HTTP 404'
        ? 'No encontramos ese perfil profesional.'
        : 'No se pudo cargar el perfil. Inténtalo de nuevo.',
      profileResult.error.message !== 'HTTP 404',
    );
    return;
  }

  const profile = profileResult.profile;
  if (!readStoredCity() && profile.city) state.city = profile.city;
  renderCities(cities);
  renderProfile(profile);
}

async function init() {
  document.body.setAttribute('aria-busy', 'true');
  state.city = readStoredCity() || CONFIG.DEFAULT_CITY;
  applyPageLinks();
  bindEvents();

  const specialistId = new URLSearchParams(window.location.search)
    .get('especialista_id');
  if (specialistId !== null) {
    try {
      await cargarPerfilPublico(specialistId);
    } catch (error) {
      console.error('[Worknet] No se pudo cargar el perfil profesional:', error);
      mostrarErrorPerfilPublico('No se pudo cargar el perfil. Inténtalo de nuevo.', true);
    } finally {
      document.body.classList.remove('is-loading');
      document.body.setAttribute('aria-busy', 'false');
    }
    return;
  }

  const [profileResult, citiesResult] = await Promise.all([
    Api.getProfile()
      .then((profile) => ({ profile }))
      .catch((error) => ({ error })),
    Api.getCities()
      .then((cities) => ({ cities }))
      .catch((error) => ({ error })),
  ]);

  const cities = citiesResult.cities || FALLBACK.cities;
  if (citiesResult.error) {
    console.error('[Worknet] No se pudieron cargar las ciudades:', citiesResult.error);
  }

  // Si la persona no eligió ciudad antes, usa la de su perfil
  renderCities(cities);
  if (profileResult.profile) {
    state.authenticated = true;
    state.accountType = profileResult.profile.accountType || 'client';
    if (!readStoredCity() && profileResult.profile.city) state.city = profileResult.profile.city;
    renderCities(cities);
    renderProfile(profileResult.profile);
  } else {
    state.authenticated = false;
    state.accountType = 'guest';
    if (profileResult.error.message === 'HTTP 401') {
      clearSessionHint();
      window.location.assign('/Perfil%20Profesional/Iniciar_Sesion.html');
      document.body.classList.remove('is-loading');
      document.body.setAttribute('aria-busy', 'false');
      return;
    }
    console.error('[Worknet] No se pudo cargar el perfil:', profileResult.error);
    mostrarErrorPerfilPublico('No se pudo cargar tu perfil. Inténtalo de nuevo.', true);
  }
  document.body.classList.remove('is-loading');
  document.body.setAttribute('aria-busy', 'false');
}

document.addEventListener('DOMContentLoaded', init);