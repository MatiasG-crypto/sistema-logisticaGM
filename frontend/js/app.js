/**
 * ====================================================================
 * SISTEMA LOGÍSTICO MERCADO LIBRE & CONTROL OPERATIVO BDO - TESI
 * Estilo visual: tema oscuro sobrio (100% en español)
 * Residente: Gil Matias David Eduardo (Matrícula: 202219822)
 * Cliente de la API REST (server.py). Sin datos locales ni modo demo:
 * sin sesión válida solo se muestra el inicio de sesión.
 * ====================================================================
 */
'use strict';

const API = '/api';
const R = { ADMIN: 'ADMINISTRADOR', OPE: 'OPERADOR', REP: 'REPARTIDOR' };
const CLAVE_TOKEN = 'meli_token';
const CLAVE_TEMA = 'meli_tema';
const TEMAS = { azul: '#03121e', negro: '#141415', grises: '#181818' };

// Módulos: quién los ve, dónde se agrupan y su icono.
const MODULOS = [
    { id: 'nomina-repartidor', etq: 'Mi nómina y estadísticas', etqAdmin: 'Nómina y cobro', corta: 'Nómina', icono: 'fa-wallet', color: 'nav-ico', grupo: 'Nómina y ganancias', roles: [R.ADMIN, R.REP] },
    { id: 'finanzas', etq: 'Corte general de nómina', corta: 'Finanzas', icono: 'fa-chart-pie', color: 'nav-ico', grupo: 'Nómina y ganancias', roles: [R.ADMIN] },
    { id: 'mis-rutas', etq: 'Mis paquetes asignados', etqAdmin: 'Paquetes en ruta', corta: 'Paquetes', icono: 'fa-motorcycle', color: 'nav-ico', grupo: 'Rutas y paquetería', roles: [R.ADMIN, R.REP] },
    { id: 'reportar-rechazo', etq: 'Registrar rechazo ML', corta: 'Rechazo', icono: 'fa-barcode', color: 'nav-ico', grupo: 'Rutas y paquetería', roles: [R.ADMIN, R.OPE] },
    { id: 'agencias', etq: 'Recepción por agencias', corta: 'Agencias', icono: 'fa-building-circle-check', color: 'nav-ico', grupo: 'Operación y administración', roles: [R.ADMIN, R.OPE] },
    { id: 'bodega-reasignacion', etq: 'Bodega y reasignación', corta: 'Bodega', icono: 'fa-warehouse', color: 'nav-ico', grupo: 'Operación y administración', roles: [R.ADMIN, R.OPE] },
    { id: 'paquetes', etq: 'Inventario general ML', corta: 'Inventario', icono: 'fa-boxes-stacked', color: 'nav-ico', grupo: 'Operación y administración', roles: [R.ADMIN, R.OPE] },
    { id: 'asistencia', etq: 'Asistencia diaria', corta: 'Asistencia', icono: 'fa-clipboard-user', color: 'nav-ico', grupo: 'Operación y administración', roles: [R.ADMIN, R.OPE] },
    { id: 'personal', etq: 'Cuentas y personal', corta: 'Personal', icono: 'fa-users-gear', color: 'nav-ico', grupo: 'Operación y administración', roles: [R.ADMIN] }
];
const INICIO_POR_ROL = { [R.ADMIN]: 'finanzas', [R.OPE]: 'paquetes', [R.REP]: 'nomina-repartidor' };

const ESTADOS = {
    EN_BODEGA: ['En bodega', 'b-amber'], ASIGNADO: ['Asignado', 'b-sky'], EN_RUTA: ['En ruta', 'b-cyan'],
    ENTREGADO: ['Entregado', 'b-emerald'], RECHAZADO: ['Rechazado', 'b-rose'], NO_ENTREGADO: ['No entregado', 'b-violet'],
    DEVUELTO: ['Devuelto', 'b-slate']
};
const ASISTENCIAS = ['PRESENTE', 'RETARDO', 'FALTA', 'JUSTIFICANTE'];
const AGENCIAS = {
    Biker: { icono: 'fa-motorcycle', c: 'sky', sub: 'Rutas rápidas en motocicleta' },
    Juquila: { icono: 'fa-van-shuttle', c: 'emerald', sub: 'Rutas foráneas / Chalco' },
    BDO: { icono: 'fa-warehouse', c: 'cyan', sub: 'Estación central Zoquiapan' }
};

// Estado en memoria: se borra por completo al cerrar sesión.
const S = {};
function reiniciarEstado() {
    S.usuario = null;
    S.forzado = false;
    S.modulo = null;
    S.pk = new Map();           // paquetes de la lista visible, por id
    S.usuarios = new Map();     // usuarios (módulo Personal), por id
    S.nom = { id: null, fecha: null, data: null, reps: null, req: 0 };
    S.fin = { filtro: 'TODOS', pagos: [], cortes: [], fecha: null, metricas: null };
    S.rutas = { filtro: 'RELEVANTES', lista: [] };
    S.inv = { lista: [], req: 0 };
    S.liq = null;
    S.accion = null;
    S.asig = null;
    S.usuarioEdit = null;
}
S.token = null;
reiniciarEstado();

// ---------------------------------------------------------------- utilidades
const $ = (id) => document.getElementById(id);
const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const pad = (n) => String(n).padStart(2, '0');
const fechaISO = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const hoyLocal = () => fechaISO(new Date());
const parseFecha = (s) => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d); };
const sumarDias = (s, n) => { const d = parseFecha(s); d.setDate(d.getDate() + n); return fechaISO(d); };
const fmtFecha = (s) => (s ? s.slice(0, 10).split('-').reverse().join('/') : '—');
const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
const mesCorto = (m) => { const [y, mm] = m.split('-'); return `${MESES[Number(mm) - 1] || mm} ${y}`; };
const moneda = (n) => '$' + Number(n || 0).toLocaleString('es-MX', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const pct = (n) => `${Number(n || 0).toFixed(1)}%`;
const guardar = (clave, valor) => { try { valor == null ? localStorage.removeItem(clave) : localStorage.setItem(clave, valor); } catch (e) { /* almacenamiento bloqueado: la sesión dura solo esta pestaña */ } };
const leer = (clave) => { try { return localStorage.getItem(clave); } catch (e) { return null; } };
const puedeVer = (id) => !!S.usuario && MODULOS.some((m) => m.id === id && m.roles.includes(S.usuario.rol));
const esAdmin = () => S.usuario && S.usuario.rol === R.ADMIN;
const badgeEstado = (e) => { const [t, c] = ESTADOS[e] || [e, 'b-slate']; return `<span class="badge ${c}">${esc(t)}</span>`; };
const setTexto = (id, t) => { $(id).textContent = t; };

function opcion(valor, texto, deshabilitada) {
    const o = document.createElement('option');
    o.value = valor;
    o.textContent = texto;
    if (deshabilitada) o.disabled = true;
    return o;
}

function mostrarError(id, msg) {
    const el = $(id);
    el.textContent = msg || '';
    el.classList.toggle('hidden', !msg);
}

// ---------------------------------------------------------------- avisos y sonido
let temporizadorToast = null;
function toast(msg, tipo = 'ok') {
    const caja = $('toast-notificacion');
    const iconos = {
        ok: ['fa-circle-check text-pos', 'toast-ok'],
        error: ['fa-circle-xmark text-neg', 'toast-error'],
        info: ['fa-circle-info text-tx2', 'toast-info']
    };
    const [ic, borde] = iconos[tipo] || iconos.info;
    $('toast-icono').innerHTML = `<i class="fa-solid ${ic}"></i>`;
    setTexto('toast-mensaje', msg);
    caja.classList.remove('toast-ok', 'toast-error', 'toast-info', 'opacity-0', 'pointer-events-none', 'translate-y-2');
    caja.classList.add(borde);
    clearTimeout(temporizadorToast);
    temporizadorToast = setTimeout(() => caja.classList.add('opacity-0', 'pointer-events-none', 'translate-y-2'), tipo === 'error' ? 7000 : 4000);
}
function toastError(e) {
    if (e && e.manejado) return;
    toast((e && e.message) || String(e), 'error');
}

let audioCtx = null;
function beep(frecuencia, tipo, volumen, duracion) {
    try {
        audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.type = tipo;
        osc.frequency.setValueAtTime(frecuencia, audioCtx.currentTime);
        gain.gain.setValueAtTime(volumen, audioCtx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + duracion);
        osc.start();
        osc.stop(audioCtx.currentTime + duracion);
    } catch (e) { /* sin audio disponible: el aviso visual basta */ }
}
const beepEntrega = () => beep(1760, 'sine', 0.12, 0.18);
const beepRechazo = () => beep(320, 'sawtooth', 0.15, 0.25);

// ---------------------------------------------------------------- cliente de la API
async function api(ruta, { method = 'GET', body } = {}) {
    const tokenInicial = S.token;
    const headers = { Accept: 'application/json' };
    if (S.token) headers.Authorization = `Bearer ${S.token}`;
    if (body !== undefined) headers['Content-Type'] = 'application/json';
    let resp;
    try {
        resp = await fetch(API + ruta, { method, headers, body: body !== undefined ? JSON.stringify(body) : undefined });
    } catch (e) {
        throw new Error(`No se pudo conectar con el servidor (${e.message}). Revisa tu conexión e inténtalo de nuevo.`);
    }
    let data = null;
    try { data = await resp.json(); } catch (e) { /* respuesta sin JSON: se informa abajo */ }
    if (tokenInicial !== S.token) throw Object.assign(new Error('La sesión cambió'), { manejado: true });
    if (resp.status === 401 && ruta !== '/auth/login') {
        limpiarSesion('Tu sesión expiró o fue cerrada. Inicia sesión de nuevo.');
        throw Object.assign(new Error('Sesión expirada'), { manejado: true, status: 401 });
    }
    if (resp.status === 403 && data && data.codigo === 'CAMBIAR_PASSWORD') {
        mostrarCambioPassword(true);
        throw Object.assign(new Error(data.mensaje || 'Debes cambiar tu contraseña'), { manejado: true, status: 403 });
    }
    if (!resp.ok || !data || data.ok === false) {
        throw Object.assign(new Error((data && data.mensaje) || `Error ${resp.status} del servidor`), { status: resp.status, codigo: data && data.codigo });
    }
    return data;
}

// Deshabilita los botones de envío mientras corre la operación; el error se muestra en `errId` o como aviso.
async function enviar(contenedor, fn, errId) {
    const botones = contenedor.querySelectorAll('button[type="submit"]');
    botones.forEach((b) => { b.disabled = true; });
    if (errId) mostrarError(errId, '');
    try {
        await fn();
    } catch (e) {
        if (!e.manejado) { errId ? mostrarError(errId, e.message) : toastError(e); }
    } finally {
        botones.forEach((b) => { b.disabled = false; });
    }
}

// ---------------------------------------------------------------- vistas y sesión
function mostrarVista(v) {
    $('vista-carga').classList.toggle('hidden', v !== 'carga');
    $('vista-auth').classList.toggle('hidden', v !== 'login');
    $('app-shell').classList.toggle('hidden', v !== 'app');
    $('nav-movil').classList.toggle('hidden', v !== 'app');
    if (v !== 'cambiar') $('vista-cambiar-password').classList.add('hidden');
    if (v === 'login') $('login-identificador').focus();
}

function limpiarSesion(mensajeLogin) {
    S.token = null;
    disparador = null;
    guardar(CLAVE_TOKEN, null);
    clearTimeout(temporizadorBusqueda);
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());
    // Vaciar todo rastro de datos del usuario anterior
    document.querySelectorAll('tbody[id], .js-limpiar, nav#nav-lateral, nav#nav-movil, #historial-cuerpo, #liq-resumen').forEach((el) => { el.innerHTML = ''; });
    document.querySelectorAll('[data-dato], [id^="recibo-"], #accion-mensaje, #accion-titulo, #asignar-guia, #asignar-destinatario, #reset-nombre, #usuario-titulo, #historial-titulo, #toast-mensaje').forEach((el) => { el.textContent = ''; });
    ['select-repartidor-nomina', 'lote-repartidor', 'scan-indiv-repartidor', 'asignar-repartidor'].forEach((id) => { $(id).innerHTML = ''; });
    document.querySelectorAll('form').forEach((f) => f.reset());
    ['busqueda-inventario', 'filtro-agencia-inventario', 'filtro-estado-inventario'].forEach((id) => { $(id).value = ''; });
    document.querySelectorAll('canvas').forEach((c) => { const g = typeof Chart !== 'undefined' && Chart.getChart(c); if (g) g.destroy(); });
    document.querySelectorAll('main > section').forEach((s) => s.classList.add('hidden'));
    $('btn-imprimir-recibo').disabled = true;
    $('btn-exportar-nomina').disabled = true;
    reiniciarEstado();
    mostrarVista('login');
    mostrarError('login-error', mensajeLogin || '');
}

async function cerrarSesion() {
    let aviso = '';
    try {
        await api('/auth/logout', { method: 'POST' });
    } catch (e) {
        if (e.manejado) return; // la sesión ya estaba vencida: limpiarSesion ya corrió
        aviso = `Sesión cerrada en este equipo, pero el servidor respondió: ${e.message}`;
    }
    limpiarSesion(aviso);
    if (!aviso) toast('Sesión cerrada correctamente', 'info');
}

function aplicarTema(tema) {
    const t = TEMAS[tema] ? tema : 'azul';
    document.documentElement.dataset.tema = t;
    guardar(CLAVE_TEMA, t);
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', TEMAS[t]);
    document.querySelectorAll('[data-tema-select]').forEach((s) => { s.value = t; });
    if (S.modulo === 'finanzas' && S.fin && S.fin.metricas) pintarMetricas(S.fin.metricas);
}

async function iniciarSesion(usuario) {
    S.usuario = usuario;
    if (usuario.debe_cambiar_password) { mostrarCambioPassword(true); return; }
    S.forzado = false;
    const partes = (usuario.nombre_completo || '').split(' ').filter(Boolean);
    setTexto('user-avatar-initials', ((partes[0] || '?')[0] + ((partes[1] || '')[0] || '')).toUpperCase());
    setTexto('user-display-name', usuario.nombre_completo);
    setTexto('user-display-role', `${usuario.rol} • ${usuario.matricula_empleado}`);
    setTexto('encabezado-fecha', new Date().toLocaleDateString('es-MX', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }));
    $('payout-fecha').value = hoyLocal();
    $('payout-fecha').max = hoyLocal();
    $('asistencia-fecha-picker').value = hoyLocal();
    $('asistencia-fecha-picker').max = hoyLocal();
    const esRep = usuario.rol === R.REP;
    document.querySelectorAll('.col-repartidor').forEach((th) => th.classList.toggle('hidden', esRep));
    document.querySelectorAll('.col-rutas-acc').forEach((th) => th.classList.toggle('hidden', esRep));
    $('btn-rechazo-rapido').classList.toggle('hidden', esRep);
    $('rutas-aviso-solo-lectura').classList.toggle('hidden', !esRep);
    aplicarTema(leer(CLAVE_TEMA) || document.documentElement.dataset.tema || 'azul');
    construirNavegacion();
    mostrarVista('app');
    navegar(INICIO_POR_ROL[usuario.rol]);
}

function construirNavegacion() {
    const visibles = MODULOS.filter((m) => m.roles.includes(S.usuario.rol));
    const grupos = [...new Set(visibles.map((m) => m.grupo))];
    const lat = $('nav-lateral');
    lat.innerHTML = '';
    grupos.forEach((g) => {
        const bloque = document.createElement('div');
        const titulo = document.createElement('span');
        titulo.className = 'nav-group';
        titulo.textContent = g;
        const lista = document.createElement('div');
        lista.className = 'space-y-1';
        visibles.filter((m) => m.grupo === g).forEach((m) => {
            const b = document.createElement('button');
            b.type = 'button';
            b.id = `nav-${m.id}`;
            b.dataset.accion = 'ir';
            b.dataset.modulo = m.id;
            b.className = 'nav-btn nav-item-inactive';
            const ic = document.createElement('i');
            ic.className = `fa-solid ${m.icono} fa-fw ${m.color}`;
            ic.setAttribute('aria-hidden', 'true');
            const tx = document.createElement('span');
            tx.textContent = (esAdmin() && m.etqAdmin) || m.etq;
            b.append(ic, tx);
            lista.appendChild(b);
        });
        bloque.append(titulo, lista);
        lat.appendChild(bloque);
    });
    const mov = $('nav-movil');
    mov.innerHTML = '';
    visibles.forEach((m) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.id = `navm-${m.id}`;
        b.dataset.accion = 'ir';
        b.dataset.modulo = m.id;
        b.className = 'nav-movil-btn';
        const ic = document.createElement('i');
        ic.className = `fa-solid ${m.icono} fa-fw`;
        ic.setAttribute('aria-hidden', 'true');
        const tx = document.createElement('span');
        tx.textContent = m.corta || m.etq.split(' ')[0];
        b.append(ic, tx);
        mov.appendChild(b);
    });
}

// ---------------------------------------------------------------- navegación
function navegar(id) {
    if (!S.usuario || S.forzado) return;
    if (!puedeVer(id)) { toast('No tienes acceso a ese módulo.', 'error'); return; }
    document.querySelectorAll('main > section').forEach((s) => s.classList.add('hidden'));
    $(`modulo-${id}`).classList.remove('hidden');
    MODULOS.forEach((m) => {
        const lat = $(`nav-${m.id}`);
        const mov = $(`navm-${m.id}`);
        const activo = m.id === id;
        if (lat) {
            lat.className = `nav-btn ${activo ? 'nav-item-active' : 'nav-item-inactive'}`;
            activo ? lat.setAttribute('aria-current', 'page') : lat.removeAttribute('aria-current');
        }
        if (mov) activo ? mov.setAttribute('aria-current', 'page') : mov.removeAttribute('aria-current');
    });
    S.modulo = id;
    window.scrollTo(0, 0);
    cargarModulo(id);
}

const CARGADORES = {
    'nomina-repartidor': () => cargarNomina(),
    'mis-rutas': () => cargarMisRutas(),
    'reportar-rechazo': async () => { $('input-rechazo-guia').focus(); },
    'agencias': () => cargarAgencias(),
    'bodega-reasignacion': () => cargarBodega(),
    'finanzas': () => cargarFinanzas(),
    'paquetes': () => cargarInventario(),
    'asistencia': () => cargarAsistencia(),
    'personal': () => cargarPersonal()
};

// Ejecuta el cargador del módulo; si falla, muestra el error en lugar de dejar "Cargando..."
async function cargarModulo(id) {
    try {
        await CARGADORES[id]();
        restaurarFoco(); // la tabla se repinta y el botón pulsado deja de existir
    } catch (e) {
        if (e.manejado) return;
        document.querySelectorAll(`#modulo-${id} tbody`).forEach((tb) => {
            if (tb.querySelector('.cargando')) filaInfo(tb.id, 12, esc(e.message), 'error');
        });
        toastError(e);
    }
}
const refrescar = () => { if (S.modulo) cargarModulo(S.modulo); };

function filaInfo(tbodyId, cols, html, clase = 'vacio') {
    $(tbodyId).innerHTML = `<tr><td colspan="${cols}" class="${clase}">${html}</td></tr>`;
}
const cargandoTabla = (tbodyId, cols) => filaInfo(tbodyId, cols, '<i class="fa-solid fa-spinner fa-spin mr-2" aria-hidden="true"></i>Cargando...', 'vacio cargando');

// ---------------------------------------------------------------- diálogos
// Al cerrar un diálogo el foco vuelve al botón que lo abrió (la acción lo deshabilita mientras corre, así que el navegador no lo recuerda).
let disparador = null;
function restaurarFoco() {
    if (document.activeElement && document.activeElement !== document.body) return;
    const h = document.querySelector('main > section:not(.hidden) h2');
    if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }); }
}
function abrirDlg(id) {
    const d = $(id);
    if (!d.open) {
        d.showModal();
        d.addEventListener('close', () => {
            if (disparador && disparador.isConnected && !disparador.disabled) disparador.focus({ preventScroll: true });
            else restaurarFoco();
        }, { once: true });
    }
    const primero = d.querySelector('input:not([disabled]):not([type="checkbox"]), select:not([disabled]), textarea');
    if (primero) primero.focus();
    return d;
}
const cerrarDlg = (id) => { const d = $(id); if (d.open) d.close(); };

// Confirmación (con motivo opcional). onOk corre con el diálogo abierto; si falla, el error se ve ahí mismo.
function pedirAccion({ titulo, mensaje, boton = 'Confirmar', tono = 'primary', motivo = null, onOk }) {
    S.accion = { onOk, motivo };
    setTexto('accion-titulo', titulo);
    setTexto('accion-mensaje', mensaje);
    $('accion-motivo-wrap').classList.toggle('hidden', !motivo);
    $('accion-motivo').value = '';
    if (motivo) setTexto('accion-motivo-label', motivo.etiqueta || 'Motivo (mínimo 5 caracteres)');
    const ok = $('accion-ok');
    ok.textContent = boton;
    ok.className = `btn ${tono === 'danger' ? 'btn-danger' : 'btn-primary'}`;
    mostrarError('accion-error', '');
    abrirDlg('dlg-accion');
    if (!motivo) ok.focus();
}

// ---------------------------------------------------------------- CSV seguro
function celdaCsv(v) {
    let t = v == null ? '' : String(v);
    if (typeof v !== 'number' && /^[=+\-@\t\r]/.test(t)) t = `'${t}`; // neutraliza fórmulas de Excel
    return `"${t.replace(/"/g, '""')}"`;
}
function descargarCsv(nombre, encabezados, filas) {
    const lineas = [encabezados, ...filas].map((f) => f.map(celdaCsv).join(','));
    const blob = new Blob(['﻿' + lineas.join('\r\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${nombre}_${hoyLocal()}.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

// =====================================================================
// NÓMINA SEMANAL (ADMIN: elige repartidor; REPARTIDOR: la propia)
// =====================================================================
async function cargarNomina() {
    const admin = esAdmin();
    const selector = $('admin-selector-nomina-repartidor');
    selector.classList.toggle('hidden', !admin);
    selector.classList.toggle('flex', admin);
    cargandoTabla('tabla-corte-semanal-body', 9);
    if (admin) {
        if (!S.nom.reps) {
            const d = await api('/usuarios');
            S.nom.reps = d.usuarios.filter((u) => u.id_rol === 3);
            const sel = $('select-repartidor-nomina');
            sel.innerHTML = '';
            S.nom.reps.forEach((u) => sel.appendChild(opcion(u.id_usuario, `${u.nombre} ${u.apellidos} (${u.matricula_empleado})${u.activo ? '' : ' - inactivo'}`)));
        }
        if (!S.nom.reps.length) { filaInfo('tabla-corte-semanal-body', 9, 'No hay repartidores registrados.'); return; }
        if (!S.nom.id || !S.nom.reps.some((u) => u.id_usuario === S.nom.id)) S.nom.id = S.nom.reps[0].id_usuario;
        $('select-repartidor-nomina').value = String(S.nom.id);
    } else {
        S.nom.id = S.usuario.id_usuario;
    }
    if (!S.nom.fecha) S.nom.fecha = hoyLocal();
    await pintarNomina();
}

async function pintarNomina() {
    const req = ++S.nom.req;
    cargandoTabla('tabla-corte-semanal-body', 9);
    $('btn-imprimir-recibo').disabled = true;
    $('btn-exportar-nomina').disabled = true;
    const q = new URLSearchParams({ fecha: S.nom.fecha });
    if (esAdmin()) q.set('id_repartidor', S.nom.id);
    const d = await api(`/nomina/semanal?${q}`);
    if (req !== S.nom.req) return; // llegó una respuesta más nueva
    S.nom.data = d;
    const t = d.totales;
    const hoy = hoyLocal();
    const semanaActual = d.semana_inicio <= hoy && hoy <= sumarDias(d.semana_inicio, 6);
    setTexto('nomina-semana-rango', `${fmtFecha(d.semana_inicio)} al ${fmtFecha(d.semana_fin)}${semanaActual ? ' (actual)' : ''}`);
    $('btn-semana-next').disabled = sumarDias(d.semana_inicio, 7) > hoy;

    setTexto('rep-cobro-hoy', moneda(d.hoy.paga));
    setTexto('rep-sub-hoy', `${d.hoy.entregados} paquete(s) entregado(s) hoy`);
    setTexto('rep-neto-semana', moneda(t.neto));
    setTexto('rep-sub-neto', `Paga ${moneda(t.paga)} + bonos ${moneda(t.bonos)} - descuentos ${moneda(t.descuentos)} | liquidado ${moneda(t.liquidado)}, pendiente ${moneda(t.pendiente)}`);
    setTexto('rep-efectividad-pct', pct(t.efectividad));
    const nivel = !t.asignados ? 'Sin actividad en la semana' : t.efectividad >= 90 ? 'Nivel excelente' : t.efectividad >= 70 ? 'Nivel bueno' : 'Por mejorar';
    setTexto('rep-efectividad-badge', nivel);
    setTexto('rep-total-entregados-semana', String(t.entregados));
    setTexto('rep-rechazos-semana', `${t.rechazados} rechazo(s) en la semana`);

    const etiquetas = { LIQUIDADO: ['Liquidado', 'b-emerald'], POR_LIQUIDAR: ['Por liquidar', 'b-amber'], SIN_ENTREGAS: ['Sin entregas', 'b-slate'], FUTURO: ['Futuro', 'b-slate'] };
    $('tabla-corte-semanal-body').innerHTML = d.dias.map((x) => {
        const [txt, cls] = etiquetas[x.estado] || [x.estado, 'b-slate'];
        return `<tr>
            <td class="font-medium text-tx">${esc(x.dia)}</td><td class="font-mono">${esc(fmtFecha(x.fecha))}</td>
            <td class="text-center font-mono">${x.asignados}</td><td class="text-center font-mono">${x.entregados}</td>
            <td class="text-center font-mono ${x.rechazados ? 'text-neg' : 'text-tx3'}">${x.rechazados}</td><td class="text-center font-mono">${pct(x.efectividad)}</td>
            <td class="text-right font-mono">${x.entregados ? moneda(x.tarifa) : '—'}</td><td class="text-right font-mono font-semibold">${moneda(x.paga)}</td>
            <td class="text-center"><span class="badge ${cls}">${esc(txt)}</span></td></tr>`;
    }).join('');
    setTexto('tf-entregados', String(t.entregados));
    setTexto('tf-rechazos', String(t.rechazados));
    setTexto('tf-efectividad', pct(t.efectividad));
    setTexto('tf-paga', moneda(t.paga));
    setTexto('tf-bonos', moneda(t.bonos));
    setTexto('tf-descuentos', moneda(t.descuentos));
    setTexto('tf-neto', moneda(t.neto));
    setTexto('tf-liquidado', moneda(t.liquidado));
    setTexto('tf-pendiente', moneda(t.pendiente));
    prepararRecibo(d);
    $('btn-imprimir-recibo').disabled = false;
    $('btn-exportar-nomina').disabled = false;
}

function prepararRecibo(d) {
    const t = d.totales;
    const rep = esAdmin() ? (S.nom.reps || []).find((u) => u.id_usuario === d.repartidor.id_usuario) : S.usuario;
    const matricula = (rep && rep.matricula_empleado) || String(d.repartidor.id_usuario);
    const agencia = (rep && rep.agencia_asignada) || 'BDO';
    setTexto('recibo-semana', `${fmtFecha(d.semana_inicio)} al ${fmtFecha(d.semana_fin)}`);
    setTexto('recibo-repartidor', d.repartidor.nombre);
    setTexto('recibo-matricula', matricula);
    setTexto('recibo-agencia', agencia);
    setTexto('recibo-efectividad', pct(t.efectividad));
    setTexto('recibo-firma-rep', `${d.repartidor.nombre} (${matricula})`);
    setTexto('recibo-folio', `NOM-${matricula}-${d.semana_inicio.replace(/-/g, '')}`);
    setTexto('recibo-fecha', fmtFecha(hoyLocal()));
    const estatus = t.paga === 0 && t.bonos === 0 && t.descuentos === 0 ? 'SIN MOVIMIENTOS'
        : t.pendiente <= 0 && t.liquidado > 0 ? 'LIQUIDADO'
            : t.liquidado > 0 ? 'LIQUIDADO PARCIAL' : 'PENDIENTE DE LIQUIDAR';
    setTexto('recibo-estatus', estatus);

    const etq = { LIQUIDADO: 'Liquidado', POR_LIQUIDAR: 'Por liquidar', SIN_ENTREGAS: 'Sin entregas', FUTURO: 'Futuro' };
    $('recibo-dias-body').innerHTML = (d.dias || []).map((x) => `<tr>
        <td>${esc(x.dia)}</td><td>${esc(fmtFecha(x.fecha))}</td>
        <td class="text-center">${x.asignados}</td><td class="text-center">${x.entregados}</td>
        <td class="text-center">${x.rechazados}</td><td class="text-center">${pct(x.efectividad)}</td>
        <td class="text-right">${x.entregados ? moneda(x.tarifa) : '—'}</td>
        <td class="text-right">${moneda(x.paga)}</td><td class="text-center">${esc(etq[x.estado] || x.estado)}</td></tr>`).join('');

    setTexto('recibo-entregados', String(t.entregados));
    setTexto('recibo-tarifa', t.entregados ? moneda(t.paga / t.entregados) : '-');
    setTexto('recibo-subtotal', moneda(t.paga));
    setTexto('recibo-rechazos', String(t.rechazados));
    setTexto('recibo-bonos', moneda(t.bonos));
    setTexto('recibo-descuentos', (t.descuentos ? `-${moneda(t.descuentos)}` : moneda(0)));
    setTexto('recibo-neto', `${moneda(t.neto)} MXN`);
    setTexto('recibo-liquidado', moneda(t.liquidado));
    setTexto('recibo-pendiente', moneda(t.pendiente));
}

function exportarNominaRepartidor() {
    const d = S.nom.data;
    if (!d) { toast('No hay nómina cargada para exportar.', 'info'); return; }
    const t = d.totales;
    const filas = (d.dias || []).map((x) => [
        d.repartidor.nombre, x.dia, x.fecha, x.asignados, x.entregados, x.rechazados,
        pct(x.efectividad), x.entregados ? x.tarifa : 0, x.paga, x.estado
    ]);
    filas.push(['TOTAL SEMANA', `${d.semana_inicio} al ${d.semana_fin}`, '', t.asignados, t.entregados, t.rechazados, pct(t.efectividad), '', t.paga, `Neto ${t.neto} (Bonos ${t.bonos}, Desc ${t.descuentos})`]);
    descargarCsv(`nomina_semanal_${d.repartidor.id_usuario}`,
        ['Repartidor', 'Dia', 'Fecha', 'Asignados', 'Entregados', 'Rechazos', 'Efectividad', 'Tarifa', 'Paga del dia', 'Estatus'],
        filas);
}

function moverSemana(dias) {
    const base = S.nom.data ? S.nom.data.semana_inicio : S.nom.fecha;
    S.nom.fecha = dias === 0 ? hoyLocal() : sumarDias(base, dias);
    return pintarNomina().catch((e) => {
        if (!e.manejado) filaInfo('tabla-corte-semanal-body', 9, esc(e.message), 'error');
        throw e;
    });
}

// =====================================================================
// MIS RUTAS (REPARTIDOR: solo consulta día anterior / rechazados / asignados;
//            ADMIN: controla y registra los movimientos)
// =====================================================================
const esDiaAnterior = (p) => (p.fecha_ingreso || '').slice(0, 10) < hoyLocal();
const esRechazo = (p) => p.estado_paquete === 'RECHAZADO' || p.estado_paquete === 'NO_ENTREGADO';
const esPendienteRuta = (p) => p.estado_paquete === 'ASIGNADO' || p.estado_paquete === 'EN_RUTA';
const FILTROS_RUTAS = {
    RELEVANTES: (p) => esDiaAnterior(p) || p.reasignado > 0 || esRechazo(p) || esPendienteRuta(p) || (p.fecha_entrega || '').slice(0, 10) === hoyLocal(),
    ANTERIORES: (p) => esDiaAnterior(p) || p.reasignado > 0,
    RECHAZADOS: (p) => esRechazo(p),
    TODOS: () => true
};

async function cargarMisRutas() {
    const rep = S.usuario.rol === R.REP;
    const cols = rep ? 6 : 8;
    setTexto('t-rutas', rep ? 'Mis paquetes asignados (solo consulta)' : 'Paquetes en ruta y pendientes');
    setTexto('rutas-subtitulo', rep
        ? 'Consulta los paquetes que llevas, incluyendo del día anterior, reasignados o rechazados'
        : 'Control operativo de paquetes en ruta, del día anterior y rechazados');
    cargandoTabla('tabla-mis-paquetes-body', cols);
    const d = await api('/paquetes');
    S.rutas.lista = d.paquetes || [];
    S.pk = new Map(S.rutas.lista.map((p) => [p.id_paquete, p]));
    const hoy = hoyLocal();
    const activos = S.rutas.lista.filter(esPendienteRuta);
    const antORech = S.rutas.lista.filter((p) => (esDiaAnterior(p) || p.reasignado > 0 || esRechazo(p)) && p.estado_paquete !== 'ENTREGADO');
    const hechosHoy = S.rutas.lista.filter((p) => p.estado_paquete === 'ENTREGADO' && (p.fecha_entrega || '').slice(0, 10) === hoy);
    setTexto('contador-paquetes-ruta', String(activos.length));
    setTexto('contador-anteriores-rech', String(antORech.length));
    setTexto('contador-completados', String(hechosHoy.length));
    pintarMisRutas();
}

function pintarMisRutas() {
    const rep = S.usuario.rol === R.REP;
    const cols = rep ? 6 : 8;
    document.querySelectorAll('#pills-rutas .pill').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.filtro === S.rutas.filtro)));
    const lista = S.rutas.lista.filter(FILTROS_RUTAS[S.rutas.filtro] || FILTROS_RUTAS.RELEVANTES);
    if (!lista.length) { filaInfo('tabla-mis-paquetes-body', cols, 'No hay paquetes que coincidan con este filtro.'); return; }
    const fila = (p) => {
        const origen = [];
        if (esDiaAnterior(p)) origen.push(`<span class="badge b-amber" title="Ingreso ${esc(fmtFecha(p.fecha_ingreso))}">Día anterior (${esc(fmtFecha(p.fecha_ingreso))})</span>`);
        if (p.reasignado > 0) origen.push('<span class="badge b-cyan">Reasignado</span>');
        if (!origen.length) origen.push(`<span class="badge b-slate">Hoy (${esc(p.etiqueta_ruta || '#')})</span>`);

        let accHtml = '';
        if (!rep) {
            let acc = '<span class="text-tx3">Completado</span>';
            if (p.estado_paquete === 'ASIGNADO') {
                acc = `<button type="button" class="btn btn-sm btn-primary" data-accion="ruta-iniciar" data-id="${p.id_paquete}">Iniciar ruta</button>
                       <button type="button" class="btn btn-sm btn-danger" data-accion="ruta-rechazar" data-id="${p.id_paquete}">Rechazar</button>`;
            } else if (p.estado_paquete === 'EN_RUTA') {
                acc = `<button type="button" class="btn btn-sm btn-ok" data-accion="ruta-entregar" data-id="${p.id_paquete}">Entregar</button>
                       <button type="button" class="btn btn-sm btn-danger" data-accion="ruta-rechazar" data-id="${p.id_paquete}">Rechazar</button>`;
            }
            accHtml = `<td class="text-center space-x-1 whitespace-nowrap">${acc}</td>`;
        }
        const motivo = p.motivo_incidencia && p.estado_paquete !== 'ENTREGADO' ? `<div class="text-xs text-neg mt-1">${esc(p.motivo_incidencia)}</div>` : '';
        return `<tr>
            <td class="guia">${esc(p.codigo_guia)}</td>
            <td class="space-y-1">${origen.join(' ')}</td>
            <td>${esc(p.agencia)}</td>
            <td class="font-medium text-tx">${esc(p.destinatario)}</td>
            <td class="text-tx2">${esc(p.direccion_entrega)}${motivo}</td>
            ${rep ? '' : `<td>${esc(p.nombre_repartidor || 'En bodega')}</td>`}
            <td class="text-center">${badgeEstado(p.estado_paquete)}</td>
            ${accHtml}</tr>`;
    };
    $('tabla-mis-paquetes-body').innerHTML = lista.map(fila).join('');
}

const cambiarEstatus = (id, cuerpo) => api(`/paquetes/${encodeURIComponent(id)}/estatus`, { method: 'PATCH', body: cuerpo });

// =====================================================================
// REGISTRAR RECHAZO (escáner: Enter envía; éxito limpia y reenfoca)
// =====================================================================
async function enviarRechazo(form) {
    const guia = $('input-rechazo-guia').value.trim();
    if (!guia) { $('input-rechazo-guia').focus(); throw new Error('Escanea o escribe la guía del paquete.'); }
    const obs = $('textarea-rechazo-obs').value.trim();
    const motivo = $('select-rechazo-motivo').value + (obs ? ` - ${obs}` : '');
    try {
        const d = await api(`/paquetes/${encodeURIComponent(guia)}/rechazar?por=guia`, { method: 'PATCH', body: { motivo_incidencia: motivo } });
        beepRechazo();
        toast(d.mensaje || `Guía ${guia} enviada a Bodega`);
        $('input-rechazo-guia').value = '';
        $('textarea-rechazo-obs').value = '';
        mostrarError('rechazo-error', '');
        $('input-rechazo-guia').focus();
    } catch (e) {
        if (e.status === 404) e.message = `No se encontró la guía ${guia}${S.usuario.rol === R.REP ? ' entre tus paquetes' : ''}.`;
        else if (e.status === 409) e.message = `No se puede rechazar la guía ${guia}: ${e.message}`;
        throw e;
    }
}

// =====================================================================
// AGENCIAS: resumen + ingreso por lote e individual
// =====================================================================
const asistenciaOk = (r) => r.estado_asistencia === 'PRESENTE' || r.estado_asistencia === 'RETARDO';
async function repartidoresActivos() {
    return (await api('/usuarios/repartidores-activos')).repartidores;
}
function llenarSelectRepartidores(sel, reps, textoVacio) {
    sel.innerHTML = '';
    if (textoVacio) sel.appendChild(opcion('', textoVacio));
    reps.forEach((r) => sel.appendChild(opcion(r.id_usuario, `${r.nombre_completo} (${r.matricula_empleado}) - ${asistenciaOk(r) ? r.estado_asistencia.toLowerCase() : 'sin asistencia hoy'}`, !asistenciaOk(r))));
}

async function cargarAgencias() {
    const [resumen, reps] = await Promise.all([api('/agencias/resumen'), repartidoresActivos()]);
    $('agencias-cards').innerHTML = Object.entries(AGENCIAS).map(([nombre, meta]) => {
        const r = (resumen.agencias || {})[nombre] || { total: 0, en_bodega: 0, en_ruta: 0, entregados: 0, rechazados: 0 };
        const c = meta.c;
        return `<div class="stat">
            <div class="flex items-center justify-between mb-4">
                <div class="flex items-center gap-3">
                    <div class="avatar"><i class="fa-solid ${meta.icono}" aria-hidden="true"></i></div>
                    <div><h3 class="h-sec">Agencia ${esc(nombre)}</h3><span class="meta">${esc(meta.sub)}</span></div>
                </div>
                <span class="font-mono text-sm font-medium text-tx2">${r.total} paq</span>
            </div>
            <div class="grid grid-cols-4 gap-2 text-center pt-4 rule-top">
                <div><span class="text-sm font-mono font-semibold text-tx block">${r.en_bodega}</span><span class="meta block">Bodega</span></div>
                <div><span class="text-sm font-mono font-semibold text-tx block">${r.en_ruta}</span><span class="meta block">En ruta</span></div>
                <div><span class="text-sm font-mono font-semibold text-pos block">${r.entregados}</span><span class="meta block">Entregados</span></div>
                <div><span class="text-sm font-mono font-semibold text-neg block">${r.rechazados}</span><span class="meta block">Rechazos</span></div>
            </div></div>`;
    }).join('');
    const prev = [$('lote-repartidor').value, $('scan-indiv-repartidor').value];
    llenarSelectRepartidores($('lote-repartidor'), reps, 'Dejar en bodega central (sin asignar)');
    llenarSelectRepartidores($('scan-indiv-repartidor'), reps, 'En bodega');
    $('lote-repartidor').value = prev[0] || '';
    $('scan-indiv-repartidor').value = prev[1] || '';
}

async function enviarLote() {
    const cantidad = Number($('lote-cantidad').value);
    if (!Number.isInteger(cantidad) || cantidad < 1 || cantidad > 500) throw new Error('La cantidad debe ser un entero entre 1 y 500.');
    const body = { cantidad, agencia: $('lote-agencia').value };
    if ($('lote-zona').value.trim()) body.zona = $('lote-zona').value.trim();
    if ($('lote-repartidor').value) body.id_repartidor = Number($('lote-repartidor').value);
    const d = await api('/paquetes/lote', { method: 'POST', body });
    beepEntrega();
    toast(d.mensaje || `Se ingresaron ${d.cantidad} paquetes`);
    $('lote-cantidad').value = '';
    refrescar();
}

async function enviarIndividual() {
    const body = {
        codigo_guia: $('scan-indiv-guia').value.trim(),
        destinatario: $('scan-indiv-destinatario').value.trim(),
        direccion_entrega: $('scan-indiv-direccion').value.trim(),
        agencia: $('scan-indiv-agencia').value
    };
    if (!body.codigo_guia) { $('scan-indiv-guia').focus(); throw new Error('Escanea o escribe la guía.'); }
    if (!body.destinatario || !body.direccion_entrega) throw new Error('Destinatario y dirección son obligatorios.');
    const extra = { etiqueta_ruta: 'scan-indiv-etiqueta', codigo_postal: 'scan-indiv-cp', zona: 'scan-indiv-zona' };
    Object.entries(extra).forEach(([campo, id]) => { if ($(id).value.trim()) body[campo] = $(id).value.trim(); });
    if ($('scan-indiv-repartidor').value) body.id_repartidor = Number($('scan-indiv-repartidor').value);
    const d = await api('/paquetes', { method: 'POST', body });
    beepEntrega();
    toast(d.mensaje || `Guía ${d.guia || body.codigo_guia} ingresada`);
    ['scan-indiv-guia', 'scan-indiv-destinatario', 'scan-indiv-direccion'].forEach((id) => { $(id).value = ''; });
    $('scan-indiv-guia').focus();
    refrescar();
}

// =====================================================================
// BODEGA Y REASIGNACIÓN
// =====================================================================
async function cargarBodega() {
    cargandoTabla('tabla-bodega-rechazados-body', 7);
    const d = await api('/bodega/rechazados');
    S.pk = new Map(d.paquetes.map((p) => [p.id_paquete, p]));
    setTexto('contador-bodega-total', String(d.total));
    if (!d.paquetes.length) { filaInfo('tabla-bodega-rechazados-body', 7, 'No hay paquetes en bodega ni rechazados pendientes.'); return; }
    $('tabla-bodega-rechazados-body').innerHTML = d.paquetes.map((p) => {
        const enBodega = p.estado_paquete === 'EN_BODEGA';
        const botones = enBodega
            ? `<button type="button" class="btn btn-sm btn-warn" data-accion="asignar" data-id="${p.id_paquete}">Asignar</button>`
            : `<button type="button" class="btn btn-sm btn-warn" data-accion="reasignar" data-id="${p.id_paquete}">Reasignar</button>
               <button type="button" class="btn btn-sm" data-accion="a-bodega" data-id="${p.id_paquete}">A bodega</button>`;
        return `<tr>
            <td class="guia">${esc(p.codigo_guia)}${p.reasignado ? ' <span class="badge b-slate">reasignado</span>' : ''}</td><td>${esc(p.agencia)}</td>
            <td><div class="font-medium text-tx">${esc(p.destinatario)}</div><div class="text-xs text-tx3">${esc(p.direccion_entrega)}</div></td>
            <td>${esc(p.nombre_repartidor_previo || '—')}</td><td class="text-tx2 max-w-xs">${esc(p.motivo_incidencia || '—')}</td>
            <td class="text-center">${badgeEstado(p.estado_paquete)}</td>
            <td class="text-center space-x-1 whitespace-nowrap">${botones}
                <button type="button" class="btn btn-sm btn-danger" data-accion="devolver" data-id="${p.id_paquete}">Devolver</button></td></tr>`;
    }).join('');
}

// Asignar (EN_BODEGA/ASIGNADO) o reasignar (RECHAZADO/NO_ENTREGADO/EN_BODEGA)
async function abrirAsignar(p, modo) {
    S.asig = { id: p.id_paquete, modo };
    setTexto('asignar-titulo', modo === 'reasignar' ? 'Reasignar paquete a nueva ruta' : p.estado_paquete === 'ASIGNADO' ? 'Cambiar el repartidor del paquete' : 'Asignar paquete a un repartidor');
    setTexto('asignar-guia', p.codigo_guia);
    setTexto('asignar-destinatario', `${p.destinatario} - ${p.direccion_entrega}`);
    const sel = $('asignar-repartidor');
    sel.innerHTML = '';
    sel.appendChild(opcion('', 'Cargando repartidores...', true));
    mostrarError('asignar-error', '');
    abrirDlg('dlg-asignar');
    try {
        const reps = await repartidoresActivos();
        llenarSelectRepartidores(sel, reps, 'Selecciona un repartidor...');
        if (!reps.some(asistenciaOk)) mostrarError('asignar-error', 'Ningún repartidor tiene asistencia de hoy. Regístrala en Asistencia diaria.');
    } catch (e) {
        sel.innerHTML = '';
        if (!e.manejado) mostrarError('asignar-error', e.message);
    }
}

async function enviarAsignar() {
    const id = $('asignar-repartidor').value;
    if (!id) throw new Error('Selecciona un repartidor.');
    const d = await api(`/paquetes/${S.asig.id}/${S.asig.modo}`, { method: 'PATCH', body: { id_repartidor: Number(id) } });
    cerrarDlg('dlg-asignar');
    toast(d.mensaje || 'Paquete asignado');
    refrescar();
}

// =====================================================================
// INVENTARIO GENERAL + HISTORIAL
// =====================================================================
let temporizadorBusqueda = null;
async function cargarInventario() {
    const req = ++S.inv.req;
    cargandoTabla('tabla-paquetes-inventario-body', 7);
    const q = new URLSearchParams();
    if ($('filtro-estado-inventario').value) q.set('estado', $('filtro-estado-inventario').value);
    if ($('filtro-agencia-inventario').value) q.set('agencia', $('filtro-agencia-inventario').value);
    if ($('busqueda-inventario').value.trim()) q.set('busqueda', $('busqueda-inventario').value.trim());
    const d = await api(`/paquetes?${q}`);
    if (req !== S.inv.req) return;
    S.inv.lista = d.paquetes;
    S.pk = new Map(d.paquetes.map((p) => [p.id_paquete, p]));
    setTexto('contador-inventario', `(${d.total} paquete${d.total === 1 ? '' : 's'})`);
    if (!d.paquetes.length) { filaInfo('tabla-paquetes-inventario-body', 7, 'Ningún paquete coincide con los filtros.'); return; }
    $('tabla-paquetes-inventario-body').innerHTML = d.paquetes.map((p) => {
        let acc = `<button type="button" class="btn btn-sm" data-accion="historial" data-id="${p.id_paquete}">Historial</button>`;
        if (p.estado_paquete === 'EN_BODEGA' || p.estado_paquete === 'ASIGNADO') {
            acc += ` <button type="button" class="btn btn-sm btn-warn" data-accion="asignar" data-id="${p.id_paquete}">${p.estado_paquete === 'ASIGNADO' ? 'Cambiar repartidor' : 'Asignar'}</button>`;
        }
        if (p.estado_paquete === 'ASIGNADO') {
            acc += ` <button type="button" class="btn btn-sm btn-primary" data-accion="ruta-iniciar" data-id="${p.id_paquete}">Iniciar ruta</button>`;
        }
        if (p.estado_paquete === 'EN_RUTA') {
            acc += ` <button type="button" class="btn btn-sm btn-ok" data-accion="ruta-entregar" data-id="${p.id_paquete}">Entregar</button>
                     <button type="button" class="btn btn-sm btn-danger" data-accion="ruta-rechazar" data-id="${p.id_paquete}">Rechazar</button>`;
        }
        if (p.estado_paquete === 'ENTREGADO' && esAdmin()) {
            acc += p.id_corte
                ? ' <span class="badge b-slate" title="Ya está en un corte liquidado">Liquidado</span>'
                : ` <button type="button" class="btn btn-sm btn-danger" data-accion="revertir" data-id="${p.id_paquete}">Revertir entrega</button>`;
        }
        return `<tr>
            <td class="guia">${esc(p.codigo_guia)}</td><td>${esc(p.agencia)}</td>
            <td><div class="font-medium text-tx">${esc(p.destinatario)}</div><div class="text-xs text-tx3">${esc(p.direccion_entrega)}</div></td>
            <td>${esc(p.zona || '—')}</td><td>${esc(p.nombre_repartidor || 'En bodega')}</td>
            <td class="text-center">${badgeEstado(p.estado_paquete)}</td>
            <td class="text-center space-x-1 whitespace-nowrap">${acc}</td></tr>`;
    }).join('');
}

async function abrirHistorial(id) {
    const cuerpo = $('historial-cuerpo');
    setTexto('historial-titulo', 'Historial del paquete');
    cuerpo.innerHTML = '<p class="text-tx3"><i class="fa-solid fa-spinner fa-spin mr-2" aria-hidden="true"></i>Cargando bitácora...</p>';
    abrirDlg('dlg-historial');
    try {
        const d = await api(`/paquetes/${encodeURIComponent(id)}/historial`);
        const p = d.paquete;
        setTexto('historial-titulo', `Historial de la guía ${p.codigo_guia}`);
        const movs = d.historial.map((h) => `<li class="border-l-2 border-line-strong pl-3 pb-3">
            <div class="flex flex-wrap items-center gap-2">
                <span class="font-mono text-tx3">${esc(h.fecha_movimiento)}</span>
                ${h.estado_anterior ? badgeEstado(h.estado_anterior) + '<i class="fa-solid fa-arrow-right" aria-hidden="true"></i>' : ''}${badgeEstado(h.estado_nuevo)}
            </div>
            <div class="text-tx2 mt-1">${esc(h.usuario_responsable || 'Sistema')} <span class="text-tx3">(${esc(h.nombre_rol || '—')})</span></div>
            ${h.motivo ? `<div class="text-tx3 mt-1">Motivo: ${esc(h.motivo)}</div>` : ''}</li>`).join('');
        cuerpo.innerHTML = `<div class="p-3 well space-y-1">
                <div><span class="text-tx3">Destinatario:</span> <strong class="text-tx font-medium">${esc(p.destinatario)}</strong></div>
                <div><span class="text-tx3">Dirección:</span> ${esc(p.direccion_entrega)}</div>
                <div><span class="text-tx3">Agencia:</span> ${esc(p.agencia)} &nbsp; <span class="text-tx3">Estado actual:</span> ${badgeEstado(p.estado_paquete)}</div>
            </div>
            ${movs ? `<ol class="mt-3">${movs}</ol>` : '<p class="text-tx3">Sin movimientos registrados.</p>'}`;
    } catch (e) {
        cuerpo.innerHTML = `<p class="text-neg font-medium">${esc(e.manejado ? '' : e.message)}</p>`;
    }
}

function exportarInventario() {
    if (!S.inv.lista.length) { toast('No hay paquetes para exportar.', 'info'); return; }
    descargarCsv('inventario_paquetes',
        ['ID', 'Guia', 'Agencia', 'Etiqueta', 'Destinatario', 'Direccion', 'CP', 'Zona', 'Repartidor', 'Estado', 'Motivo incidencia', 'Fecha ingreso'],
        S.inv.lista.map((p) => [p.id_paquete, p.codigo_guia, p.agencia, p.etiqueta_ruta, p.destinatario, p.direccion_entrega, p.codigo_postal, p.zona, p.nombre_repartidor || 'En bodega', p.estado_paquete, p.motivo_incidencia, p.fecha_ingreso]));
}

// =====================================================================
// FINANZAS (ADMIN)
// =====================================================================
const FILTROS_PAGOS = {
    TODOS: () => true,
    PENDIENTES: (r) => r.pagado_en_fecha == null && r.entregas_pendientes > 0,
    RECHAZOS: (r) => r.rechazados_hoy > 0,
    PAGADOS: (r) => r.pagado_en_fecha != null
};

async function cargarFinanzas() {
    cargandoTabla('tabla-agent-payouts-body', 8);
    cargandoTabla('tabla-cortes-body', 11);
    S.fin.fecha = $('payout-fecha').value || hoyLocal();
    const [met, pag, cor] = await Promise.allSettled([
        api('/dashboard/metricas'), api(`/cortes/pendientes?fecha=${S.fin.fecha}`), api('/cortes')
    ]);
    const fallos = [met, pag, cor].filter((r) => r.status === 'rejected' && !r.reason.manejado);
    if (met.status === 'fulfilled') pintarMetricas(met.value);
    if (pag.status === 'fulfilled') { S.fin.pagos = pag.value.repartidores; pintarPagos(); }
    else if (!pag.reason.manejado) filaInfo('tabla-agent-payouts-body', 8, esc(pag.reason.message), 'error');
    if (cor.status === 'fulfilled') { S.fin.cortes = cor.value.cortes; pintarCortes(); }
    else if (!cor.reason.manejado) filaInfo('tabla-cortes-body', 11, esc(cor.reason.message), 'error');
    if (fallos.length) toastError(fallos[0].reason);
}

async function cargarPagos() {
    S.fin.fecha = $('payout-fecha').value || hoyLocal();
    cargandoTabla('tabla-agent-payouts-body', 8);
    try {
        const d = await api(`/cortes/pendientes?fecha=${S.fin.fecha}`);
        S.fin.pagos = d.repartidores;
        pintarPagos();
    } catch (e) {
        if (!e.manejado) filaInfo('tabla-agent-payouts-body', 8, esc(e.message), 'error');
        throw e;
    }
}

function grafica(canvasId, config) {
    if (typeof Chart === 'undefined') { toast('No se pudo cargar la librería de gráficas (Chart.js).', 'error'); return; }
    const canvas = $(canvasId);
    const previa = Chart.getChart(canvas);
    if (previa) previa.destroy();
    if (config) new Chart(canvas, config);
}

function pintarMetricas(d) {
    S.fin.metricas = d;
    const mensual = d.mensual || [];
    const actual = mensual[mensual.length - 1] || { comisiones: 0, entregados: 0, mes: '' };
    const f = d.finanzas || {};
    setTexto('kpi-comisiones-mes', String(actual.entregados));
    setTexto('kpi-comisiones-sub', actual.mes ? `Paquetes entregados en ${mesCorto(actual.mes)}` : '');
    setTexto('kpi-liquidado', moneda(f.nomina_liquidada_mes));
    setTexto('kpi-liquidado-sub', 'Cortes pagados en el mes en curso');
    setTexto('kpi-pendiente', moneda(f.pendiente_total));
    setTexto('kpi-pendiente-sub', 'Entregas aún sin corte');
    setTexto('kpi-promedio-tarifa', moneda(f.tarifa_promedio));

    const cs = getComputedStyle(document.documentElement);
    const colAcc = cs.getPropertyValue('--acc').trim() || '#00d2ff';
    const colTx = cs.getPropertyValue('--tx').trim() || '#f0f9ff';
    const colTx2 = cs.getPropertyValue('--tx2').trim() || '#bae6fd';
    const colTx3 = cs.getPropertyValue('--tx3').trim() || '#7dd3fc';
    const colNeg = cs.getPropertyValue('--neg').trim() || '#fb7185';
    const colWarn = cs.getPropertyValue('--warn').trim() || '#fbbf24';
    const colLine = cs.getPropertyValue('--line').trim() || 'rgba(255,255,255,0.12)';
    const colCard = cs.getPropertyValue('--bg-page').trim() || '#03121e';
    const colRaised = cs.getPropertyValue('--bg-sticky').trim() || '#092438';

    const mono = { family: "'IBM Plex Mono', ui-monospace, monospace", size: 12 };
    const sans = { family: "'IBM Plex Sans', system-ui, sans-serif", size: 12 };
    const tooltip = { backgroundColor: colRaised, borderColor: colLine, borderWidth: 1, titleColor: colTx, bodyColor: colTx2, padding: 12, cornerRadius: 8, titleFont: sans, bodyFont: sans };
    const hayMensual = mensual.some((m) => m.entregados > 0 || m.comisiones > 0);
    $('chart-vacio-comisiones').classList.toggle('hidden', hayMensual);
    grafica('chart-comisiones', {
        data: {
            labels: mensual.map((m) => mesCorto(m.mes)),
            datasets: [
                { type: 'bar', label: 'Nómina liquidada (MXN)', data: mensual.map((m) => m.comisiones), backgroundColor: mensual.map((m, i) => (i === mensual.length - 1 ? colAcc : 'rgba(56,189,248,0.34)')), borderRadius: 4, maxBarThickness: 44, yAxisID: 'y', order: 2 },
                { type: 'line', label: 'Entregas', data: mensual.map((m) => m.entregados), borderColor: colTx2, backgroundColor: colTx, borderWidth: 2, stepped: true, pointRadius: 3, pointHoverRadius: 5, yAxisID: 'y1', order: 1 }
            ]
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            plugins: { legend: { align: 'start', labels: { color: colTx2, font: sans, boxWidth: 12, boxHeight: 12 } }, tooltip },
            scales: {
                x: { ticks: { color: colTx3, font: mono }, grid: { color: colLine }, border: { color: colLine } },
                y: { beginAtZero: true, ticks: { color: colTx3, font: mono }, grid: { color: colLine }, border: { display: false } },
                y1: { beginAtZero: true, position: 'right', ticks: { color: colTx3, precision: 0, font: mono }, grid: { drawOnChartArea: false }, border: { display: false } }
            }
        }
    });

    const p = d.paquetes || {};
    const partes = [
        ['Entregados', p.entregados || 0, colAcc], ['En ruta / asignados', (p.en_ruta || 0) + (p.asignados || 0), colTx2],
        ['En bodega', p.en_bodega || 0, colWarn], ['Rechazados / no entregados', (p.rechazados || 0) + (p.no_entregados || 0), colNeg],
        ['Devueltos', p.devueltos || 0, '#475569']
    ];
    const total = partes.reduce((a, x) => a + x[1], 0);
    $('donut-vacio').classList.toggle('hidden', total > 0);
    $('donut-centro').classList.toggle('hidden', total === 0);
    setTexto('donut-center-pct', pct(p.efectividad_porcentaje));
    setTexto('stat-entregados-breakdown', String(p.entregados || 0));
    setTexto('stat-enruta-breakdown', String(partes[1][1]));
    setTexto('stat-rechazos-breakdown', String(partes[3][1]));
    grafica('chart-distribucion', total === 0 ? null : {
        type: 'doughnut',
        data: { labels: partes.map((x) => x[0]), datasets: [{ data: partes.map((x) => x[1]), backgroundColor: partes.map((x) => x[2]), borderColor: colCard, borderWidth: 2 }] },
        options: { responsive: true, maintainAspectRatio: false, cutout: '76%', plugins: { legend: { display: false }, tooltip } }
    });
}

function pintarPagos() {
    document.querySelectorAll('#pills-payouts .pill').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.filtro === S.fin.filtro)));
    const filas = S.fin.pagos.filter(FILTROS_PAGOS[S.fin.filtro]);
    const pendientes = S.fin.pagos.filter(FILTROS_PAGOS.PENDIENTES);
    $('btn-liquidar-todo').disabled = !pendientes.length;
    if (!filas.length) {
        filaInfo('tabla-agent-payouts-body', 8, S.fin.pagos.length ? 'Ningún repartidor coincide con este filtro.' : 'No hay repartidores para la fecha elegida.');
        return;
    }
    $('tabla-agent-payouts-body').innerHTML = filas.map((r) => {
        const pagado = r.pagado_en_fecha != null;
        const estatus = pagado ? `<span class="badge b-emerald">Pagado ${esc(moneda(r.pagado_en_fecha))}</span>`
            : r.entregas_pendientes > 0 ? '<span class="badge b-amber">Pendiente</span>' : '<span class="badge b-slate">Sin entregas</span>';
        return `<tr>
            <td><div class="font-medium text-tx">${esc(r.nombre)} ${r.activo ? '' : '<span class="badge b-rose">Inactivo</span>'}</div><div class="text-xs text-tx3 font-mono">${esc(r.matricula_empleado)}</div></td>
            <td>${esc(r.agencia_asignada)}</td>
            <td class="text-center font-mono">${r.entregados_hoy} / ${r.asignados_hoy}${r.rechazados_hoy ? ` <span class="text-neg" title="Rechazos">(${r.rechazados_hoy} rech.)</span>` : ''}</td>
            <td class="text-center font-mono">${pct(r.efectividad)}</td><td class="text-right font-mono">${moneda(r.tarifa)}</td>
            <td class="text-right font-mono font-semibold">${moneda(r.total_pendiente)}<div class="text-xs text-tx3 font-normal">${r.entregas_pendientes} entrega(s)</div></td>
            <td class="text-center">${estatus}</td>
            <td class="text-center space-x-1 whitespace-nowrap">
                <button type="button" class="btn btn-sm btn-primary" data-accion="liquidar" data-id="${r.id_usuario}" ${pagado || !r.entregas_pendientes ? 'disabled' : ''}>Liquidar</button>
                <button type="button" class="btn btn-sm" data-accion="auditar" data-id="${r.id_usuario}">Ver nómina</button></td></tr>`;
    }).join('');
}

function pintarCortes() {
    if (!S.fin.cortes.length) { filaInfo('tabla-cortes-body', 11, 'Aún no hay cortes liquidados.'); return; }
    $('tabla-cortes-body').innerHTML = S.fin.cortes.map((c) => `<tr>
        <td class="font-mono">#${esc(c.id_corte)}</td><td class="font-mono">${esc(fmtFecha(c.fecha_corte))}</td>
        <td><div class="font-medium text-tx">${esc(c.nombre_repartidor)}</div><div class="text-xs text-tx3 font-mono">${esc(c.matricula_empleado)}</div></td>
        <td class="text-center font-mono">${c.total_entregados}</td><td class="text-right font-mono">${moneda(c.tarifa_aplicada)}</td>
        <td class="text-right font-mono">${moneda(c.subtotal_entregas)}</td><td class="text-right font-mono">${moneda(c.bono_adicional)}</td>
        <td class="text-right font-mono">${moneda(c.descuentos)}</td><td class="text-right font-mono font-semibold">${moneda(c.total_pagar)}</td>
        <td class="text-center"><span class="badge b-emerald">${esc(c.estado_pago)}</span></td><td>${esc(c.nombre_administrador)}</td></tr>`).join('');
}

function exportarPagosDia() {
    if (!S.fin.pagos.length) { toast('No hay datos del corte para exportar.', 'info'); return; }
    const fecha = S.fin.fecha || hoyLocal();
    const filas = S.fin.pagos.map((r) => [
        fecha, r.matricula_empleado, r.nombre, r.agencia_asignada,
        r.asignados_hoy, r.entregados_hoy, r.rechazados_hoy, pct(r.efectividad),
        r.tarifa, r.entregas_pendientes, r.total_pendiente,
        r.pagado_en_fecha != null ? r.pagado_en_fecha : 0,
        r.pagado_en_fecha != null ? 'PAGADO' : (r.entregas_pendientes > 0 ? 'PENDIENTE' : 'SIN ENTREGAS')
    ]);
    const totEnt = S.fin.pagos.reduce((a, r) => a + (r.entregados_hoy || 0), 0);
    const totAsig = S.fin.pagos.reduce((a, r) => a + (r.asignados_hoy || 0), 0);
    const totRech = S.fin.pagos.reduce((a, r) => a + (r.rechazados_hoy || 0), 0);
    const totPend = S.fin.pagos.reduce((a, r) => a + (r.total_pendiente || 0), 0);
    const totPag = S.fin.pagos.reduce((a, r) => a + (r.pagado_en_fecha || 0), 0);
    filas.push(['TOTAL', '', `${S.fin.pagos.length} repartidor(es)`, '', totAsig, totEnt, totRech, '', '', '', Number(totPend.toFixed(2)), Number(totPag.toFixed(2)), '']);
    descargarCsv(`corte_del_dia_${fecha}`,
        ['Fecha', 'Matricula', 'Repartidor', 'Agencia', 'Asignados hoy', 'Entregados hoy', 'Rechazos hoy', 'Efectividad', 'Tarifa', 'Entregas pendientes', 'Pendiente por pagar', 'Pagado en fecha', 'Estatus'],
        filas);
}

function exportarCortes() {
    if (!S.fin.cortes.length) { toast('No hay cortes liquidados en el historial para exportar.', 'info'); return; }
    const filas = S.fin.cortes.map((c) => [c.id_corte, c.fecha_corte, c.nombre_repartidor, c.matricula_empleado, c.total_entregados, c.tarifa_aplicada, c.subtotal_entregas, c.bono_adicional, c.descuentos, c.total_pagar, c.estado_pago, c.observaciones, c.nombre_administrador]);
    const totEnt = S.fin.cortes.reduce((a, c) => a + (c.total_entregados || 0), 0);
    const totSub = S.fin.cortes.reduce((a, c) => a + (c.subtotal_entregas || 0), 0);
    const totBon = S.fin.cortes.reduce((a, c) => a + (c.bono_adicional || 0), 0);
    const totDes = S.fin.cortes.reduce((a, c) => a + (c.descuentos || 0), 0);
    const totPag = S.fin.cortes.reduce((a, c) => a + (c.total_pagar || 0), 0);
    filas.push(['TOTAL', '', `${S.fin.cortes.length} corte(s)`, '', totEnt, '', Number(totSub.toFixed(2)), Number(totBon.toFixed(2)), Number(totDes.toFixed(2)), Number(totPag.toFixed(2)), '', '', '']);
    descargarCsv('cortes_nomina',
        ['Folio', 'Fecha corte', 'Repartidor', 'Matricula', 'Entregados', 'Tarifa', 'Subtotal', 'Bono', 'Descuentos', 'Total pagado', 'Estado', 'Observaciones', 'Administrador'],
        filas);
}

function liquidarTodo() {
    const pendientes = S.fin.pagos.filter(FILTROS_PAGOS.PENDIENTES);
    if (!pendientes.length) { toast('No hay pagos pendientes para esa fecha.', 'info'); return; }
    const total = pendientes.reduce((a, r) => a + r.total_pendiente, 0);
    const fecha = S.fin.fecha;
    pedirAccion({
        titulo: 'Liquidar todo lo pendiente',
        mensaje: `Se liquidarán ${pendientes.length} repartidor(es) con corte al ${fmtFecha(fecha)} por un total de ${moneda(total)} MXN, sin bonos ni descuentos.\nEsta acción no se puede deshacer.`,
        boton: `Liquidar ${moneda(total)}`,
        onOk: async () => {
            const d = await api('/cortes/liquidar-todo', { method: 'POST', body: { fecha } });
            const omit = (d.omitidos || []).length ? ` Omitidos: ${d.omitidos.map((o) => `${o.nombre} (${o.motivo})`).join('; ')}.` : '';
            toast(`${d.cantidad} corte(s) liquidado(s) por ${moneda(d.total)}.${omit}`);
            refrescar();
        }
    });
}

async function abrirLiquidar(idRep) {
    S.liq = { id: idRep, fecha: S.fin.fecha, pre: null };
    $('liq-bono').value = '0';
    $('liq-descuento').value = '0';
    $('liq-obs').value = '';
    $('liq-confirmar').checked = false;
    $('liq-ok').disabled = true;
    setTexto('liq-total', '—');
    mostrarError('liq-error', '');
    $('liq-resumen').innerHTML = '<p class="text-tx3"><i class="fa-solid fa-spinner fa-spin mr-2" aria-hidden="true"></i>Calculando corte preliminar...</p>';
    abrirDlg('dlg-liquidar');
    try {
        const d = await api(`/cortes/calcular-preliminar?id_repartidor=${idRep}&fecha=${S.liq.fecha}`);
        S.liq.pre = d;
        const m = d.metricas;
        let aviso = '';
        if (d.corte_existente) aviso = `<p class="text-warn font-medium">Ya existe un corte de esta fecha por ${esc(moneda(d.corte_existente.total_pagar))}. No se puede liquidar de nuevo.</p>`;
        else if (!d.entregas_pendientes) aviso = '<p class="text-warn font-medium">No hay entregas pendientes de pago.</p>';
        $('liq-resumen').innerHTML = `<div class="p-3 well space-y-1">
            <div><strong class="text-tx font-medium">${esc(d.repartidor.nombre)}</strong> <span class="font-mono text-tx3">(${esc(d.repartidor.matricula_empleado)})</span> - ${esc(d.repartidor.agencia_asignada)}</div>
            <div>Corte al <strong>${esc(fmtFecha(d.fecha_corte))}</strong> | tarifa ${esc(moneda(d.tarifa))}</div>
            <div>Entregas pendientes: <strong>${d.entregas_pendientes}</strong> | subtotal: <strong class="font-mono font-semibold">${esc(moneda(d.subtotal_entregas))}</strong></div>
            <div class="text-tx3">Hoy: asignados ${m.asignados}, entregados ${m.entregados}, rechazados ${m.rechazados}, no entregados ${m.no_entregados}, en ruta ${m.en_ruta}, efectividad ${esc(pct(m.efectividad))}</div></div>${aviso}`;
        actualizarLiquidacion();
    } catch (e) {
        $('liq-resumen').innerHTML = '';
        if (!e.manejado) mostrarError('liq-error', e.message);
    }
}

function actualizarLiquidacion() {
    const d = S.liq && S.liq.pre;
    if (!d) return;
    const bono = Math.max(0, Number($('liq-bono').value) || 0);
    const desc = Math.max(0, Number($('liq-descuento').value) || 0);
    const total = d.subtotal_entregas + bono - desc;
    setTexto('liq-total', moneda(total));
    const bloqueado = !!d.corte_existente || !d.entregas_pendientes;
    $('liq-ok').disabled = bloqueado || !$('liq-confirmar').checked;
    mostrarError('liq-error', total < 0 ? 'El descuento no puede ser mayor que el subtotal más el bono.' : '');
}

async function enviarLiquidacion() {
    const d = S.liq.pre;
    const bono = Number($('liq-bono').value) || 0;
    const desc = Number($('liq-descuento').value) || 0;
    const obs = $('liq-obs').value.trim();
    if (bono < 0 || desc < 0) throw new Error('Bono y descuentos no pueden ser negativos.');
    if (d.subtotal_entregas + bono - desc < 0) throw new Error('El descuento no puede ser mayor que el subtotal más el bono.');
    if ((bono > 0 || desc > 0) && !obs) throw new Error('Las observaciones son obligatorias cuando hay bono o descuento.');
    const r = await api('/cortes', { method: 'POST', body: { id_repartidor: S.liq.id, fecha_corte: S.liq.fecha, bono_adicional: bono, descuentos: desc, observaciones: obs } });
    cerrarDlg('dlg-liquidar');
    toast(r.mensaje || `Corte liquidado por ${moneda(r.total_pagar)}`);
    refrescar();
}

// =====================================================================
// ASISTENCIA
// =====================================================================
async function cargarAsistencia() {
    cargandoTabla('tabla-asistencia-body', 7);
    const fecha = $('asistencia-fecha-picker').value || hoyLocal();
    const [reps, asis] = await Promise.all([repartidoresActivos(), api(`/asistencia?fecha=${fecha}`)]);
    const porUsuario = new Map(asis.registros.map((r) => [r.id_usuario, r]));
    if (!reps.length) { filaInfo('tabla-asistencia-body', 7, 'No hay repartidores activos.'); return; }
    $('tabla-asistencia-body').innerHTML = reps.map((r) => {
        const a = porUsuario.get(r.id_usuario);
        const opciones = ['<option value="">- Sin registro -</option>'].concat(ASISTENCIAS.map((e) => `<option value="${e}" ${a && a.estado === e ? 'selected' : ''}>${e[0] + e.slice(1).toLowerCase()}</option>`)).join('');
        const nombre = esc(r.nombre_completo);
        return `<tr data-id="${r.id_usuario}">
            <td><div class="font-medium text-tx">${nombre}</div><div class="text-xs text-tx3 font-mono">${esc(r.matricula_empleado)}</div></td>
            <td>${esc(r.agencia_asignada)}</td>
            <td><select class="inp" data-campo="estado" aria-label="Estado de asistencia de ${nombre}">${opciones}</select></td>
            <td><input type="time" class="inp" data-campo="hora_entrada" value="${esc(a && a.hora_entrada ? a.hora_entrada.slice(0, 5) : '')}" aria-label="Hora de entrada de ${nombre}"></td>
            <td><input type="time" class="inp" data-campo="hora_salida" value="${esc(a && a.hora_salida ? a.hora_salida.slice(0, 5) : '')}" aria-label="Hora de salida de ${nombre}"></td>
            <td><input type="text" class="inp" maxlength="200" data-campo="observaciones" value="${esc(a ? a.observaciones : '')}" aria-label="Observaciones de ${nombre}"></td>
            <td class="text-center"><button type="button" class="btn btn-sm btn-primary" data-accion="asistencia-guardar" data-id="${r.id_usuario}">Guardar</button></td></tr>`;
    }).join('');
}

async function guardarAsistencia(idUsuario, btn) {
    const fila = btn.closest('tr');
    const val = (campo) => fila.querySelector(`[data-campo="${campo}"]`).value.trim();
    if (!val('estado')) throw new Error('Elige el estado de asistencia antes de guardar.');
    const body = { id_usuario: Number(idUsuario), estado: val('estado'), fecha: $('asistencia-fecha-picker').value || hoyLocal(), observaciones: val('observaciones') };
    if (val('hora_entrada')) body.hora_entrada = val('hora_entrada');
    if (val('hora_salida')) body.hora_salida = val('hora_salida');
    const d = await api('/asistencia', { method: 'POST', body });
    toast(d.mensaje || 'Asistencia guardada');
    refrescar();
}

// =====================================================================
// PERSONAL (ADMIN)
// =====================================================================
async function cargarPersonal() {
    cargandoTabla('tabla-personal-body', 9);
    const d = await api('/usuarios');
    S.usuarios = new Map(d.usuarios.map((u) => [u.id_usuario, u]));
    S.nom.reps = null; // la lista de repartidores de Nómina se vuelve a pedir
    if (!d.usuarios.length) { filaInfo('tabla-personal-body', 9, 'No hay usuarios registrados.'); return; }
    const colores = { ADMINISTRADOR: 'b-cyan', OPERADOR: 'b-sky', REPARTIDOR: 'b-emerald' };
    $('tabla-personal-body').innerHTML = d.usuarios.map((u) => {
        const yo = u.id_usuario === S.usuario.id_usuario;
        const activo = !!u.activo;
        const botones = `<button type="button" class="btn btn-sm" data-accion="usuario-editar" data-id="${u.id_usuario}">Editar</button>`
            + (yo || u.id_rol === 1 ? '' : ` <button type="button" class="btn btn-sm ${activo ? 'btn-danger' : 'btn-ok'}" data-accion="usuario-estado" data-id="${u.id_usuario}">${activo ? 'Desactivar' : 'Activar'}</button>
               <button type="button" class="btn btn-sm btn-warn" data-accion="usuario-reset" data-id="${u.id_usuario}">Restablecer clave</button>`);
        return `<tr>
            <td class="font-mono font-medium">${esc(u.matricula_empleado)}</td><td class="font-medium text-tx">${esc(u.nombre)} ${esc(u.apellidos)}</td>
            <td>${esc(u.email)}</td><td>${esc(u.telefono || '—')}</td><td>${esc(u.agencia_asignada)}</td>
            <td><span class="badge ${colores[u.nombre_rol] || 'b-slate'}">${esc(u.nombre_rol)}</span></td>
            <td class="text-right font-mono">${u.id_rol === 3 ? moneda(u.tarifa_paquete) : '—'}</td>
            <td class="text-center"><span class="badge ${activo ? 'b-emerald' : 'b-rose'}">${activo ? 'Activo' : 'Inactivo'}</span></td>
            <td class="text-center space-x-1 whitespace-nowrap">${botones}</td></tr>`;
    }).join('');
}

function actualizarCamposUsuario() {
    $('usr-tarifa-wrap').classList.toggle('hidden', $('usr-rol').value !== '3');
}

function abrirUsuario(u) {
    S.usuarioEdit = u || null;
    const editando = !!u;
    $('form-usuario').reset();
    setTexto('usuario-titulo', editando ? `Editar a ${u.nombre} ${u.apellidos}` : 'Dar de alta nuevo personal');
    $('usr-matricula').disabled = editando;
    $('usr-rol').disabled = editando;
    $('usr-password-wrap').classList.toggle('hidden', editando);
    $('usr-aviso').classList.toggle('hidden', editando);
    if (editando) {
        $('usr-matricula').value = u.matricula_empleado;
        $('usr-rol').value = String(u.id_rol === 2 ? 2 : 3);
        $('usr-nombre').value = u.nombre;
        $('usr-apellidos').value = u.apellidos;
        $('usr-email').value = u.email;
        $('usr-telefono').value = u.telefono || '';
        $('usr-agencia').value = u.agencia_asignada || 'BDO';
        $('usr-tarifa').value = u.id_rol === 3 ? u.tarifa_paquete : '';
    } else {
        $('usr-tarifa').value = '18';
    }
    $('usr-rol').closest('div').classList.toggle('hidden', editando && u.id_rol === 1);
    actualizarCamposUsuario();
    if (editando) $('usr-tarifa-wrap').classList.toggle('hidden', u.id_rol !== 3);
    mostrarError('usr-error', '');
    abrirDlg('dlg-usuario');
}

async function enviarUsuario() {
    const editando = !!S.usuarioEdit;
    const rol = Number($('usr-rol').value);
    const cuerpo = {
        nombre: $('usr-nombre').value.trim(), apellidos: $('usr-apellidos').value.trim(), email: $('usr-email').value.trim(),
        telefono: $('usr-telefono').value.trim(), agencia_asignada: $('usr-agencia').value
    };
    if (!cuerpo.nombre || !cuerpo.apellidos || !cuerpo.email) throw new Error('Nombre, apellidos y correo son obligatorios.');
    if (!/^\S+@\S+\.\S+$/.test(cuerpo.email)) throw new Error('El correo electrónico no es válido.');
    const esRep = editando ? S.usuarioEdit.id_rol === 3 : rol === 3;
    if (esRep) {
        const t = Number($('usr-tarifa').value);
        if (!(t > 0 && t <= 1000)) throw new Error('La tarifa por paquete debe ser mayor a 0 y máximo 1000.');
        cuerpo.tarifa_paquete = t;
    }
    let d;
    if (editando) {
        d = await api(`/usuarios/${S.usuarioEdit.id_usuario}`, { method: 'PUT', body: cuerpo });
    } else {
        const matricula = $('usr-matricula').value.trim().toUpperCase();
        const password = $('usr-password').value;
        if (!matricula) throw new Error('La matrícula es obligatoria.');
        if (password.length < 8) throw new Error('La contraseña inicial debe tener al menos 8 caracteres.');
        d = await api('/usuarios', { method: 'POST', body: { ...cuerpo, matricula_empleado: matricula, password, id_rol: rol } });
    }
    cerrarDlg('dlg-usuario');
    toast(d.mensaje || 'Usuario guardado');
    refrescar();
}

function abrirReset(u) {
    S.usuarioEdit = u;
    $('form-reset').reset();
    setTexto('reset-nombre', `Usuario: ${u.nombre} ${u.apellidos} (${u.matricula_empleado})`);
    mostrarError('reset-error', '');
    abrirDlg('dlg-reset');
}

async function enviarReset() {
    const pw = $('reset-password').value;
    if (pw.length < 8) throw new Error('La contraseña debe tener al menos 8 caracteres.');
    if (pw !== $('reset-confirmar').value) throw new Error('Las contraseñas no coinciden.');
    const d = await api(`/usuarios/${S.usuarioEdit.id_usuario}/restablecer-password`, { method: 'POST', body: { password: pw } });
    cerrarDlg('dlg-reset');
    toast(d.mensaje || 'Contraseña restablecida');
}

function cambiarEstadoUsuario(u) {
    const activar = !u.activo;
    pedirAccion({
        titulo: activar ? 'Activar usuario' : 'Desactivar usuario',
        mensaje: activar
            ? `¿Activar la cuenta de ${u.nombre} ${u.apellidos}?`
            : `¿Desactivar la cuenta de ${u.nombre} ${u.apellidos}? Se cerrarán sus sesiones y no podrá iniciar sesión.`,
        boton: activar ? 'Activar' : 'Desactivar',
        tono: activar ? 'primary' : 'danger',
        onOk: async () => {
            const d = await api(`/usuarios/${u.id_usuario}/estado`, { method: 'PATCH', body: { activo: activar } });
            toast(d.mensaje || 'Estado actualizado');
            refrescar();
        }
    });
}

// =====================================================================
// CAMBIO DE CONTRASEÑA (forzado u opcional)
// =====================================================================
function mostrarCambioPassword(forzado) {
    S.forzado = forzado;
    $('form-cambiar-password').reset();
    mostrarError('pw-error', '');
    $('btn-pw-cancelar').classList.toggle('hidden', forzado);
    $('btn-pw-salir').classList.toggle('hidden', !forzado);
    setTexto('pw-aviso', forzado
        ? 'Por seguridad debes cambiar tu contraseña antes de continuar. Mínimo 8 caracteres.'
        : 'Elige una contraseña nueva de al menos 8 caracteres.');
    if (forzado) {
        document.querySelectorAll('dialog[open]').forEach((d) => d.close());
        $('app-shell').classList.add('hidden');
        $('nav-movil').classList.add('hidden');
        $('vista-auth').classList.add('hidden');
        $('vista-carga').classList.add('hidden');
    }
    $('vista-cambiar-password').classList.remove('hidden');
    $('pw-actual').focus();
}

function cerrarCambioPassword() {
    if (S.forzado) return;
    $('vista-cambiar-password').classList.add('hidden');
}

async function enviarCambioPassword() {
    const actual = $('pw-actual').value;
    const nueva = $('pw-nueva').value;
    if (!actual) throw new Error('Escribe tu contraseña actual.');
    if (nueva.length < 8) throw new Error('La contraseña nueva debe tener al menos 8 caracteres.');
    if (nueva !== $('pw-confirmar').value) throw new Error('La confirmación no coincide con la contraseña nueva.');
    if (nueva === actual) throw new Error('La contraseña nueva debe ser distinta de la actual.');
    const d = await api('/auth/cambiar-password', { method: 'POST', body: { password_actual: actual, password_nueva: nueva } });
    const eraForzado = S.forzado;
    $('form-cambiar-password').reset();
    $('vista-cambiar-password').classList.add('hidden');
    S.forzado = false;
    if (eraForzado) {
        const perfil = await api('/auth/perfil');
        await iniciarSesion(perfil.usuario);
    }
    toast(d.mensaje || 'Contraseña actualizada');
}

// =====================================================================
// EVENTOS (delegados: sin onclick con datos de usuario)
// =====================================================================
const pk = (id) => S.pk.get(Number(id));
const ACCIONES = {
    'ir': (d) => navegar(d.modulo),
    'recargar': () => refrescar(),
    'logout': () => cerrarSesion(),
    'abrir-cambiar-password': () => mostrarCambioPassword(false),
    'pw-cancelar': () => cerrarCambioPassword(),
    'cerrar-dialogo': (d, el) => el.closest('dialog').close(),
    'semana-prev': () => moverSemana(-7),
    'semana-next': () => moverSemana(7),
    'semana-actual': () => moverSemana(0),
    'imprimir-recibo': () => {
        if (!S.nom.data) return;
        // Solo el recibo se imprime cuando se pulsa el botón; Ctrl+P en otra pantalla imprime la pantalla normal
        document.body.classList.add('imprimiendo');
        window.addEventListener('afterprint', () => document.body.classList.remove('imprimiendo'), { once: true });
        window.print();
    },
    'ruta-iniciar': async (d) => {
        const r = await cambiarEstatus(d.id, { nuevo_estado: 'EN_RUTA' });
        toast(r.mensaje || 'Ruta iniciada');
        refrescar();
    },
    'ruta-entregar': (d) => {
        const p = pk(d.id);
        if (!p) return;
        pedirAccion({
            titulo: 'Confirmar entrega',
            mensaje: `Guía ${p.codigo_guia}\nDestinatario: ${p.destinatario}\n${p.direccion_entrega}\n\n¿Confirmas que el paquete fue entregado?`,
            boton: 'Sí, entregado',
            onOk: async () => {
                const r = await cambiarEstatus(p.id_paquete, { nuevo_estado: 'ENTREGADO' });
                beepEntrega();
                toast(r.mensaje || 'Paquete entregado');
                refrescar();
            }
        });
    },
    'ruta-rechazar': (d) => {
        const p = pk(d.id);
        if (!p) return;
        pedirAccion({
            titulo: 'Rechazar paquete', mensaje: `Guía ${p.codigo_guia} - ${p.destinatario}`, boton: 'Registrar rechazo', tono: 'danger',
            motivo: { etiqueta: 'Motivo del rechazo (obligatorio, mínimo 5 caracteres)' },
            onOk: async (motivo) => {
                const r = await api(`/paquetes/${p.id_paquete}/rechazar`, { method: 'PATCH', body: { motivo_incidencia: motivo } });
                beepRechazo();
                toast(r.mensaje || 'Rechazo registrado');
                refrescar();
            }
        });
    },
    'asignar': (d) => { const p = pk(d.id); if (p) return abrirAsignar(p, 'asignar'); },
    'reasignar': (d) => { const p = pk(d.id); if (p) return abrirAsignar(p, 'reasignar'); },
    'a-bodega': (d) => {
        const p = pk(d.id);
        if (!p) return;
        pedirAccion({
            titulo: 'Regresar a bodega', mensaje: `La guía ${p.codigo_guia} volverá a EN_BODEGA y se quitará del repartidor previo.`, boton: 'Regresar a bodega',
            onOk: async () => {
                const r = await cambiarEstatus(p.id_paquete, { nuevo_estado: 'EN_BODEGA' });
                toast(r.mensaje || 'Paquete en bodega');
                refrescar();
            }
        });
    },
    'devolver': (d) => {
        const p = pk(d.id);
        if (!p) return;
        pedirAccion({
            titulo: 'Devolver paquete', mensaje: `La guía ${p.codigo_guia} se marcará como DEVUELTO al remitente.`, boton: 'Marcar devuelto', tono: 'danger',
            motivo: { etiqueta: 'Motivo de la devolución (mínimo 5 caracteres)' },
            onOk: async (motivo) => {
                const r = await cambiarEstatus(p.id_paquete, { nuevo_estado: 'DEVUELTO', motivo_incidencia: motivo });
                toast(r.mensaje || 'Paquete devuelto');
                refrescar();
            }
        });
    },
    'revertir': (d) => {
        const p = pk(d.id);
        if (!p) return;
        pedirAccion({
            titulo: 'Revertir entrega', mensaje: `La guía ${p.codigo_guia} volverá a EN_RUTA y dejará de contar como entregada.`, boton: 'Revertir entrega', tono: 'danger',
            motivo: { etiqueta: 'Motivo de la reversión (obligatorio, mínimo 5 caracteres)' },
            onOk: async (motivo) => {
                const r = await cambiarEstatus(p.id_paquete, { nuevo_estado: 'EN_RUTA', motivo_incidencia: motivo });
                toast(r.mensaje || 'Entrega revertida');
                refrescar();
            }
        });
    },
    'historial': (d) => abrirHistorial(d.id),
    'exportar-inventario': () => exportarInventario(),
    'exportar-pagos-dia': () => exportarPagosDia(),
    'exportar-cortes': () => exportarCortes(),
    'exportar-nomina': () => exportarNominaRepartidor(),
    'filtro-rutas': (d) => { S.rutas.filtro = d.filtro; pintarMisRutas(); },
    'filtro-payouts': (d) => { S.fin.filtro = d.filtro; pintarPagos(); },
    'liquidar': (d) => abrirLiquidar(Number(d.id)),
    'auditar': (d) => { S.nom.id = Number(d.id); navegar('nomina-repartidor'); },
    'liquidar-todo': () => liquidarTodo(),
    'asistencia-guardar': (d, el) => guardarAsistencia(d.id, el),
    'usuario-nuevo': () => abrirUsuario(null),
    'usuario-editar': (d) => { const u = S.usuarios.get(Number(d.id)); if (u) abrirUsuario(u); },
    'usuario-estado': (d) => { const u = S.usuarios.get(Number(d.id)); if (u) cambiarEstadoUsuario(u); },
    'usuario-reset': (d) => { const u = S.usuarios.get(Number(d.id)); if (u) abrirReset(u); }
};

const ENVIOS = {
    'form-login': { errId: 'login-error', fn: async () => {
        const identificador = $('login-identificador').value.trim();
        const password = $('login-password').value;
        if (!identificador || !password) throw new Error('Escribe tu correo o matrícula y tu contraseña.');
        const d = await api('/auth/login', { method: 'POST', body: { identificador, password } });
        S.token = d.token;
        guardar(CLAVE_TOKEN, d.token);
        $('login-password').value = '';
        await iniciarSesion(d.usuario);
    } },
    'form-cambiar-password': { errId: 'pw-error', fn: enviarCambioPassword },
    'form-scan-rechazo': { errId: 'rechazo-error', fn: enviarRechazo },
    'form-lote-agencia': { errId: 'lote-error', fn: enviarLote },
    'form-scan-individual': { errId: 'indiv-error', fn: enviarIndividual },
    'form-asignar': { errId: 'asignar-error', fn: enviarAsignar },
    'form-liquidar': { errId: 'liq-error', fn: enviarLiquidacion },
    'form-usuario': { errId: 'usr-error', fn: enviarUsuario },
    'form-reset': { errId: 'reset-error', fn: enviarReset },
    'form-accion': { errId: 'accion-error', fn: async () => {
        const cfg = S.accion;
        let motivo;
        if (cfg.motivo) {
            motivo = $('accion-motivo').value.trim();
            if (motivo.length < 5) throw new Error('El motivo debe tener al menos 5 caracteres.');
        }
        await cfg.onOk(motivo);
        cerrarDlg('dlg-accion');
    } }
};

// Estas acciones no se bloquean solas (cada una gestiona su propio estado)
const SIN_BLOQUEO = new Set(['ir', 'cerrar-dialogo', 'semana-prev', 'semana-next', 'semana-actual', 'imprimir-recibo', 'exportar-nomina', 'exportar-pagos-dia', 'exportar-cortes', 'exportar-inventario', 'filtro-payouts', 'filtro-rutas', 'pw-cancelar']);
document.addEventListener('click', async (e) => {
    const el = e.target.closest('[data-accion]');
    if (!el || el.disabled) return;
    const fn = ACCIONES[el.dataset.accion];
    if (!fn) return;
    const bloquear = !SIN_BLOQUEO.has(el.dataset.accion);
    if (!el.closest('dialog')) disparador = el;
    if (bloquear) el.disabled = true;
    try {
        await fn(el.dataset, el);
    } catch (err) {
        toastError(err);
    } finally {
        if (bloquear && el.isConnected) el.disabled = false;
    }
});

document.addEventListener('submit', (e) => {
    const cfg = ENVIOS[e.target.id];
    if (!cfg) return;
    e.preventDefault();
    enviar(e.target, cfg.fn, cfg.errId);
});

document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !S.forzado && !$('vista-cambiar-password').classList.contains('hidden')) cerrarCambioPassword();
});

function programarInventario() {
    clearTimeout(temporizadorBusqueda);
    temporizadorBusqueda = setTimeout(() => cargarModulo('paquetes'), 300);
}
$('busqueda-inventario').addEventListener('input', programarInventario);
$('filtro-agencia-inventario').addEventListener('change', () => cargarModulo('paquetes'));
$('filtro-estado-inventario').addEventListener('change', () => cargarModulo('paquetes'));
$('asistencia-fecha-picker').addEventListener('change', () => cargarModulo('asistencia'));
$('payout-fecha').addEventListener('change', () => { cargarPagos().catch(toastError); });
$('select-repartidor-nomina').addEventListener('change', (e) => { S.nom.id = Number(e.target.value); S.nom.data = null; cargarModulo('nomina-repartidor'); });
$('usr-rol').addEventListener('change', actualizarCamposUsuario);
['liq-bono', 'liq-descuento'].forEach((id) => $(id).addEventListener('input', actualizarLiquidacion));
$('liq-confirmar').addEventListener('change', actualizarLiquidacion);
// Escáner: Enter en la guía pasa al siguiente campo si aún falta el destinatario (si no, envía el formulario)
$('scan-indiv-guia').addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !$('scan-indiv-destinatario').value.trim()) {
        e.preventDefault();
        $('scan-indiv-destinatario').focus();
    }
});

document.querySelectorAll('[data-tema-select]').forEach((sel) => sel.addEventListener('change', (e) => aplicarTema(e.target.value)));

// ---------------------------------------------------------------- arranque
async function arrancar() {
    aplicarTema(leer(CLAVE_TEMA) || document.documentElement.dataset.tema || 'azul');
    S.token = leer(CLAVE_TOKEN);
    if (!S.token) { mostrarVista('login'); return; }
    try {
        const d = await api('/auth/perfil');
        await iniciarSesion(d.usuario);
    } catch (e) {
        if (e.manejado) return; // 401 -> login ya mostrado; 403 -> cambio forzado ya mostrado
        S.token = null;
        mostrarVista('login');
        mostrarError('login-error', e.message);
    }
}
arrancar();
