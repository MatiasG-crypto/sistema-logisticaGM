/**
 * ====================================================================
 * SISTEMA LOGÍSTICO MERCADO LIBRE & CONTROL OPERATIVO BDO - TESI
 * Estilo visual: Dark Teal Glassmorphic (100% en Español)
 * Residente: Gil Matias David Eduardo (Matrícula: 202219822)
 * Soporte Completo: 3 Agencias (Biker, Juquila, BDO), Control de Rechazados,
 * Reasignación en Bodega, Creación de Cuentas por Admin, Nómina y Efectividad.
 * ====================================================================
 */

const API_BASE_URL = window.location.origin.includes('5000') 
    ? window.location.origin + '/api'
    : 'http://localhost:5000/api';

// Estado Global
let usuarioActual = null;
let tokenActual = null;
let listaPaquetesGlobal = [];
let listaRepartidoresGlobal = [];
let metricasGlobales = null;
let agenciasResumenGlobal = {};
let chartComisionesInstance = null;
let chartDonutInstance = null;
let filtroPayoutsActual = 'DUE';
let repartidorSeleccionadoNominaId = 3;

// Repartidores Semilla Locales (para modo offline o demostración)
let personalUsuariosLocal = [
    { id_usuario: 1, matricula_empleado: 'ADM-001', nombre: 'David Eduardo', apellidos: 'Gil Matias', email: 'admin@bdo.com.mx', telefono: '5512345678', rol: 'ADMINISTRADOR', tarifa_paquete: 0.0, agencia_asignada: 'BDO', activo: 1 },
    { id_usuario: 2, matricula_empleado: 'OPE-001', nombre: 'Carlos', apellidos: 'Mendoza Ramos', email: 'operador@bdo.com.mx', telefono: '5523456789', rol: 'OPERADOR', tarifa_paquete: 0.0, agencia_asignada: 'BDO', activo: 1 },
    { id_usuario: 3, matricula_empleado: 'REP-001', nombre: 'Alejandro', apellidos: 'Torres López', email: 'repartidor1@bdo.com.mx', telefono: '5534567890', rol: 'REPARTIDOR', tarifa_paquete: 20.0, agencia_asignada: 'Juquila', activo: 1 },
    { id_usuario: 4, matricula_empleado: 'REP-002', nombre: 'Jorge Luis', apellidos: 'Pérez Morales', email: 'repartidor2@bdo.com.mx', telefono: '5545678901', rol: 'REPARTIDOR', tarifa_paquete: 18.0, agencia_asignada: 'Biker', activo: 1 },
    { id_usuario: 5, matricula_empleado: 'REP-003', nombre: 'Manuel', apellidos: 'Reyes Flores', email: 'repartidor3@bdo.com.mx', telefono: '5556789012', rol: 'REPARTIDOR', tarifa_paquete: 18.0, agencia_asignada: 'BDO', activo: 1 }
];

// Paquetes Semilla Locales (incluyendo foto real del paquete ML: 47785072515)
let paquetesLocal = [
    {
        id_paquete: 1,
        codigo_guia: '47785072515',
        etiqueta_ruta: '#DC211_64',
        hub_estacion: 'SMX2',
        agencia: 'Juquila',
        destinatario: 'Diego Andrés (ANDRESDIEGO20220824122348)',
        direccion_entrega: 'Calle Lirios 5, Col. Jardines de San Marcos, Chalco',
        codigo_postal: '56643',
        zona: 'Chalco / Jardines de San Marcos',
        id_repartidor: 3,
        nombre_repartidor: 'Alejandro Torres López',
        estado_paquete: 'EN_RUTA',
        motivo_incidencia: null,
        fecha_ingreso: '2026-11-30 07:30:00',
        reasignado: 0
    },
    {
        id_paquete: 2,
        codigo_guia: 'ML-MX-9823019283-A',
        etiqueta_ruta: '#DC211_65',
        hub_estacion: 'SMX2',
        agencia: 'Juquila',
        destinatario: 'Roberto Sánchez Cruz',
        direccion_entrega: 'Av. Cuauhtémoc Mz 14 Lt 5, Col. Centro',
        codigo_postal: '56530',
        zona: 'Ixtapaluca Centro',
        id_repartidor: 3,
        nombre_repartidor: 'Alejandro Torres López',
        estado_paquete: 'ENTREGADO',
        motivo_incidencia: null,
        fecha_ingreso: '2026-11-30 08:30:00',
        fecha_entrega: '2026-11-30 13:45:00',
        reasignado: 0
    },
    {
        id_paquete: 3,
        codigo_guia: 'ML-MX-4729103847-B',
        etiqueta_ruta: '#DC212_10',
        hub_estacion: 'SMX2',
        agencia: 'BDO',
        destinatario: 'María del Carmen Luna',
        direccion_entrega: 'Calle Zaragoza #45, Bo. San Pedro',
        codigo_postal: '56530',
        zona: 'Ixtapaluca Centro',
        id_repartidor: 3,
        nombre_repartidor: 'Alejandro Torres López',
        estado_paquete: 'ENTREGADO',
        motivo_incidencia: null,
        fecha_ingreso: '2026-11-30 08:30:00',
        fecha_entrega: '2026-11-30 14:10:00',
        reasignado: 0
    },
    {
        id_paquete: 4,
        codigo_guia: 'ML-MX-6372819024-C',
        etiqueta_ruta: '#DC211_80',
        hub_estacion: 'SMX2',
        agencia: 'Juquila',
        destinatario: 'Fernando Aguilar Bravo',
        direccion_entrega: 'Calle Hidalgo Mz 2 Lt 8, Col. San Francisco',
        codigo_postal: '56530',
        zona: 'Ixtapaluca Centro',
        id_repartidor: 3,
        nombre_repartidor: 'Alejandro Torres López',
        estado_paquete: 'RECHAZADO',
        motivo_incidencia: 'Cliente no reconoció la compra y rechazó recibir el producto',
        fecha_ingreso: '2026-11-30 08:30:00',
        fecha_rechazo: '2026-11-30 12:20:00',
        reasignado: 0
    },
    {
        id_paquete: 5,
        codigo_guia: 'ML-BIK-1928374650-D',
        etiqueta_ruta: '#BK-091_22',
        hub_estacion: 'SMX2',
        agencia: 'Biker',
        destinatario: 'Gerardo Hinojosa Peñaloza',
        direccion_entrega: 'Circuito San Jerónimo #12, Los Héroes',
        codigo_postal: '56560',
        zona: 'Ayotla',
        id_repartidor: 4,
        nombre_repartidor: 'Jorge Luis Pérez Morales',
        estado_paquete: 'EN_RUTA',
        motivo_incidencia: null,
        fecha_ingreso: '2026-11-30 09:00:00',
        reasignado: 0
    },
    {
        id_paquete: 6,
        codigo_guia: 'ML-BIK-7788990011-G',
        etiqueta_ruta: '#BK-091_23',
        hub_estacion: 'SMX2',
        agencia: 'Biker',
        destinatario: 'Eduardo Bautista Morales',
        direccion_entrega: 'Calle Morelos #88, Col. Tlalpizahuac',
        codigo_postal: '56570',
        zona: 'Tlalpizahuac',
        id_repartidor: 4,
        nombre_repartidor: 'Jorge Luis Pérez Morales',
        estado_paquete: 'ENTREGADO',
        motivo_incidencia: null,
        fecha_ingreso: '2026-11-30 09:15:00',
        fecha_entrega: '2026-11-30 14:30:00',
        reasignado: 0
    },
    {
        id_paquete: 7,
        codigo_guia: 'ML-MX-5511223344-F',
        etiqueta_ruta: '#DC213_04',
        hub_estacion: 'SMX2',
        agencia: 'BDO',
        destinatario: 'Karla Beatriz Morales',
        direccion_entrega: 'Av. San Buenaventura #102',
        codigo_postal: '56535',
        zona: 'San Buenaventura',
        id_repartidor: 3,
        nombre_repartidor: 'Alejandro Torres López',
        estado_paquete: 'RECHAZADO',
        motivo_incidencia: 'Domicilio cerrado - No contestaron teléfono de contacto (1er intento)',
        fecha_ingreso: '2026-11-30 07:00:00',
        fecha_rechazo: '2026-11-30 13:10:00',
        reasignado: 0
    },
    {
        id_paquete: 8,
        codigo_guia: 'ML-JUQ-8273649102-E',
        etiqueta_ruta: '#JUQ-110_01',
        hub_estacion: 'SMX2',
        agencia: 'Juquila',
        destinatario: 'Patricia Velázquez',
        direccion_entrega: 'Carr. Federal Méx-Pue km 31, Zoquiapan',
        codigo_postal: '56530',
        zona: 'Zoquiapan',
        id_repartidor: null,
        nombre_repartidor: null,
        estado_paquete: 'EN_BODEGA',
        motivo_incidencia: null,
        fecha_ingreso: '2026-11-30 07:15:00',
        reasignado: 0
    },
    {
        id_paquete: 9,
        codigo_guia: 'ML-BIK-3344556677-H',
        etiqueta_ruta: '#BK-092_01',
        hub_estacion: 'SMX2',
        agencia: 'Biker',
        destinatario: 'Alejandra Jiménez Ruiz',
        direccion_entrega: 'Av. Acozac #30, Los Álamos',
        codigo_postal: '56530',
        zona: 'Ixtapaluca',
        id_repartidor: null,
        nombre_repartidor: null,
        estado_paquete: 'EN_BODEGA',
        motivo_incidencia: null,
        fecha_ingreso: '2026-11-30 07:20:00',
        reasignado: 0
    },
    {
        id_paquete: 10,
        codigo_guia: 'ML-BDO-9900112233-I',
        etiqueta_ruta: '#BDO-201_01',
        hub_estacion: 'SMX2',
        agencia: 'BDO',
        destinatario: 'Mauricio Cordero',
        direccion_entrega: 'Calle Palma #14, San Marcos Huixtoco',
        codigo_postal: '56640',
        zona: 'Chalco',
        id_repartidor: null,
        nombre_repartidor: null,
        estado_paquete: 'EN_BODEGA',
        motivo_incidencia: null,
        fecha_ingreso: '2026-11-30 07:25:00',
        reasignado: 0
    }
];

// =======================================================
// 1. INICIALIZACIÓN
// =======================================================
document.addEventListener('DOMContentLoaded', () => {
    const hoy = new Date();
    const hoyStr = hoy.toISOString().slice(0, 10);
    const datePicker = document.getElementById('asistencia-fecha-picker');
    if (datePicker) datePicker.value = hoyStr;

    // Verificar si hay sesión activa guardada
    const sesion = localStorage.getItem('meli_sesion_usuario');
    const token = localStorage.getItem('meli_token');

    if (sesion && token) {
        usuarioActual = JSON.parse(sesion);
        tokenActual = token;
        aplicarSesionUI();
        ocultarModalAuth();
        cargarDatosGlobales();
    } else {
        // Iniciar con Admin por default para visualización inmediata
        usuarioActual = {
            id_usuario: 1,
            matricula_empleado: 'ADM-001',
            nombre_completo: 'David Eduardo Gil Matias',
            email: 'admin@bdo.com.mx',
            rol: 'ADMINISTRADOR',
            tarifa_paquete: 0.0,
            agencia_asignada: 'BDO'
        };
        aplicarSesionUI();
        cargarDatosGlobales();
    }
});

function aplicarSesionUI() {
    if (!usuarioActual) return;
    document.getElementById('user-display-name').textContent = usuarioActual.nombre_completo;
    document.getElementById('user-display-role').textContent = `${usuarioActual.rol} • TESI`;
    
    const partes = usuarioActual.nombre_completo.split(' ');
    const ini = partes.length >= 2 ? (partes[0][0] + partes[1][0]).toUpperCase() : 'DG';
    document.getElementById('user-avatar-initials').textContent = ini;

    const esAdmin = (usuarioActual.rol === 'ADMINISTRADOR');

    // 1. Visibilidad estricta por rol (Admin vs Repartidor)
    document.querySelectorAll('[data-role="admin"]').forEach(el => {
        if (esAdmin) {
            el.classList.remove('hidden');
        } else {
            el.classList.add('hidden');
        }
    });

    // 2. Control de selector de auditoría en nómina
    const adminSelector = document.getElementById('admin-selector-nomina-repartidor');
    if (adminSelector) {
        if (esAdmin) {
            adminSelector.classList.remove('hidden');
        } else {
            adminSelector.classList.add('hidden');
            repartidorSeleccionadoNominaId = usuarioActual.id_usuario;
        }
    }

    // 3. Redirección por rol
    if (!esAdmin) {
        repartidorSeleccionadoNominaId = usuarioActual.id_usuario;
        navegarModulo('nomina-repartidor');
    }
}

function mostrarModalAuth() {
    document.getElementById('vista-auth').classList.remove('hidden');
}

function ocultarModalAuth() {
    document.getElementById('vista-auth').classList.add('hidden');
}

function autocompletarLogin(correo, pass) {
    document.getElementById('login-identificador').value = correo;
    document.getElementById('login-password').value = pass;
}

async function ejecutarLogin(e) {
    e.preventDefault();
    const identificador = document.getElementById('login-identificador').value.trim();
    const password = document.getElementById('login-password').value;

    try {
        const resp = await fetch(`${API_BASE_URL}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ identificador, password })
        });
        const data = await resp.json();

        if (data.ok) {
            usuarioActual = data.usuario;
            tokenActual = data.token;
            localStorage.setItem('meli_sesion_usuario', JSON.stringify(usuarioActual));
            localStorage.setItem('meli_token', tokenActual);
            ocultarModalAuth();
            aplicarSesionUI();
            cargarDatosGlobales();
            mostrarToast(`Bienvenido: ${usuarioActual.nombre_completo}`, 'success');
            return;
        } else {
            mostrarToast(data.mensaje || 'Credenciales no válidas', 'error');
            return;
        }
    } catch (err) {
        // Fallback local robusto
        let match = personalUsuariosLocal.find(u => 
            u.email.toLowerCase() === identificador.toLowerCase() || 
            u.matricula_empleado.toUpperCase() === identificador.toUpperCase()
        );

        if (!match) {
            if (identificador.includes('repartidor2') || identificador.includes('REP-002')) {
                match = personalUsuariosLocal[3];
            } else if (identificador.includes('repartidor') || identificador.includes('REP')) {
                match = personalUsuariosLocal[2];
            } else {
                match = personalUsuariosLocal[0];
            }
        }

        usuarioActual = {
            id_usuario: match.id_usuario,
            matricula_empleado: match.matricula_empleado,
            nombre_completo: `${match.nombre} ${match.apellidos}`,
            email: match.email,
            rol: match.rol,
            tarifa_paquete: match.tarifa_paquete,
            agencia_asignada: match.agencia_asignada
        };

        localStorage.setItem('meli_sesion_usuario', JSON.stringify(usuarioActual));
        ocultarModalAuth();
        aplicarSesionUI();
        cargarDatosGlobales();
        mostrarToast(`Acceso concedido como ${usuarioActual.rol}: ${usuarioActual.nombre_completo}`, 'success');
    }
}

function cerrarSesion() {
    localStorage.removeItem('meli_sesion_usuario');
    localStorage.removeItem('meli_token');
    mostrarModalAuth();
    mostrarToast('Sesión cerrada correctamente', 'info');
}

// =======================================================
// 2. NAVEGACIÓN ENTRE MÓDULOS
// =======================================================
function navegarModulo(idModulo) {
    const modulos = ['nomina-repartidor', 'mis-rutas', 'reportar-rechazo', 'agencias', 'bodega-reasignacion', 'finanzas', 'paquetes', 'asistencia', 'personal'];
    modulos.forEach(m => {
        const sec = document.getElementById(`modulo-${m}`);
        const navBtn = document.getElementById(`nav-${m}`);
        if (sec) sec.classList.add('hidden');
        if (navBtn) {
            navBtn.className = 'w-full flex items-center justify-between px-3 py-2.5 rounded-2xl text-xs nav-item-inactive';
        }
    });

    const secActiva = document.getElementById(`modulo-${idModulo}`);
    const navBtnActivo = document.getElementById(`nav-${idModulo}`);
    if (secActiva) secActiva.classList.remove('hidden');
    if (navBtnActivo) {
        navBtnActivo.className = 'w-full flex items-center justify-between px-3 py-2.5 rounded-2xl text-xs nav-item-active';
    }

    if (idModulo === 'nomina-repartidor') {
        cargarSelectRepartidoresNomina();
        actualizarVistaNominaRepartidor();
    }
    if (idModulo === 'mis-rutas') {
        renderizarMisPaquetesRuta();
    }
    if (idModulo === 'reportar-rechazo') {
        setTimeout(() => document.getElementById('input-rechazo-guia')?.focus(), 150);
    }
    if (idModulo === 'agencias') {
        cargarSelectoresAgencias();
        renderizarResumenAgencias();
    }
    if (idModulo === 'bodega-reasignacion') {
        renderizarBodegaReasignacion();
    }
    if (idModulo === 'finanzas') {
        renderizarGraficas();
        renderizarTablaPayouts();
    }
    if (idModulo === 'paquetes') {
        renderizarTablaInventario();
    }
    if (idModulo === 'asistencia') {
        cargarAsistenciaDiaria();
    }
    if (idModulo === 'personal') {
        renderizarDirectorioPersonal();
    }
}

function toggleSidebarMobile() {
    const aside = document.querySelector('aside');
    aside.classList.toggle('hidden');
    aside.classList.toggle('fixed');
    aside.classList.toggle('inset-0');
    aside.classList.toggle('z-50');
}

// =======================================================
// 3. CARGA DE DATOS & SINCRONIZACIÓN
// =======================================================
async function cargarDatosGlobales() {
    try {
        const [respMetricas, respPaquetes, respRepartidores] = await Promise.all([
            fetch(`${API_BASE_URL}/dashboard/metricas`),
            fetch(`${API_BASE_URL}/paquetes`),
            fetch(`${API_BASE_URL}/usuarios/repartidores-activos`)
        ]);

        if (respMetricas.ok && respPaquetes.ok && respRepartidores.ok) {
            const dataMetricas = await respMetricas.json();
            const dataPaquetes = await respPaquetes.json();
            const dataRepartidores = await respRepartidores.json();

            metricasGlobales = dataMetricas;
            listaPaquetesGlobal = dataPaquetes.paquetes || [];
            listaRepartidoresGlobal = dataRepartidores.repartidores || [];
            agenciasResumenGlobal = dataMetricas.agencias || {};
        } else {
            throw new Error('Fallo al obtener datos remotos');
        }
    } catch (e) {
        // Carga desde memoria local
        listaPaquetesGlobal = [...paquetesLocal];
        listaRepartidoresGlobal = personalUsuariosLocal.filter(u => u.rol === 'REPARTIDOR');
        calcularMetricasLocales();
    }

    actualizarBadgesGlobales();
    cargarSelectRepartidoresNomina();
    actualizarVistaNominaRepartidor();
    renderizarMisPaquetesRuta();
    renderizarResumenAgencias();
    renderizarBodegaReasignacion();
}

function calcularMetricasLocales() {
    const total = listaPaquetesGlobal.length;
    const entregados = listaPaquetesGlobal.filter(p => p.estado_paquete === 'ENTREGADO').length;
    const en_bodega = listaPaquetesGlobal.filter(p => p.estado_paquete === 'EN_BODEGA').length;
    const rechazados = listaPaquetesGlobal.filter(p => p.estado_paquete === 'RECHAZADO').length;
    const en_ruta = listaPaquetesGlobal.filter(p => ['ASIGNADO', 'EN_RUTA'].includes(p.estado_paquete)).length;

    const agencias = ['Biker', 'Juquila', 'BDO'];
    agenciasResumenGlobal = {};
    agencias.forEach(ag => {
        const pks = listaPaquetesGlobal.filter(p => p.agencia && p.agencia.toUpperCase() === ag.toUpperCase());
        const ent = pks.filter(p => p.estado_paquete === 'ENTREGADO').length;
        const rech = pks.filter(p => p.estado_paquete === 'RECHAZADO').length;
        const ruta = pks.filter(p => ['ASIGNADO', 'EN_RUTA'].includes(p.estado_paquete)).length;
        const bod = pks.filter(p => p.estado_paquete === 'EN_BODEGA').length;
        agenciasResumenGlobal[ag] = {
            total: pks.length,
            entregados: ent,
            rechazados: rech,
            en_ruta: ruta,
            en_bodega: bod
        };
    });
}

function actualizarBadgesGlobales() {
    const badgeTotal = document.getElementById('badge-paquetes-total');
    if (badgeTotal) badgeTotal.textContent = listaPaquetesGlobal.length;

    // Badges de bodega y rechazados
    const rechazadosBodega = listaPaquetesGlobal.filter(p => ['RECHAZADO', 'NO_ENTREGADO', 'EN_BODEGA'].includes(p.estado_paquete)).length;
    const badgeRechazados = document.getElementById('badge-rechazados-bodega');
    if (badgeRechazados) badgeRechazados.textContent = rechazadosBodega;

    const contadorBodega = document.getElementById('contador-bodega-total');
    if (contadorBodega) contadorBodega.textContent = `${rechazadosBodega} paquetes`;

    // Paquetes en ruta del usuario actual
    const misPks = listaPaquetesGlobal.filter(p => 
        p.id_repartidor === usuarioActual.id_usuario && ['ASIGNADO', 'EN_RUTA'].includes(p.estado_paquete)
    );
    const badgeMisPks = document.getElementById('badge-mis-paquetes');
    if (badgeMisPks) badgeMisPks.textContent = misPks.length;

    const contadorRuta = document.getElementById('contador-paquetes-ruta');
    if (contadorRuta) contadorRuta.textContent = misPks.length;
}

// =======================================================
// 4. PORTAL DE NÓMINA DEL REPARTIDOR (DÍA, SEMANA, EFECTIVIDAD)
// =======================================================
function cargarSelectRepartidoresNomina() {
    const select = document.getElementById('select-repartidor-nomina');
    if (!select) return;

    select.innerHTML = '';
    const repartidores = listaRepartidoresGlobal.length > 0 ? listaRepartidoresGlobal : personalUsuariosLocal.filter(u => u.rol === 'REPARTIDOR');

    repartidores.forEach(rep => {
        const opt = document.createElement('option');
        opt.value = rep.id_usuario;
        const nombre = rep.nombre_completo || `${rep.nombre} ${rep.apellidos}`;
        opt.textContent = `${rep.matricula_empleado} - ${nombre} (${rep.agencia_asignada || 'Juquila'})`;
        if (rep.id_usuario === repartidorSeleccionadoNominaId) opt.selected = true;
        select.appendChild(opt);
    });
}

function actualizarVistaNominaRepartidor() {
    const select = document.getElementById('select-repartidor-nomina');
    if (usuarioActual.rol === 'ADMINISTRADOR' && select) {
        repartidorSeleccionadoNominaId = parseInt(select.value) || 3;
    } else {
        repartidorSeleccionadoNominaId = usuarioActual.id_usuario;
    }

    // Buscar información del repartidor
    let rep = listaRepartidoresGlobal.find(r => r.id_usuario === repartidorSeleccionadoNominaId);
    if (!rep) {
        rep = personalUsuariosLocal.find(u => u.id_usuario === repartidorSeleccionadoNominaId) || personalUsuariosLocal[2];
    }

    const tarifa = parseFloat(rep.tarifa_paquete || 20.0);
    const idRep = rep.id_usuario;

    // Paquetes del repartidor
    const pks = listaPaquetesGlobal.filter(p => p.id_repartidor === idRep);
    const entregadosHoy = pks.filter(p => p.estado_paquete === 'ENTREGADO').length;
    const rechazadosHoy = pks.filter(p => p.estado_paquete === 'RECHAZADO').length;
    const asignadosHoy = pks.length;

    // Cobro al Día
    const cobroHoy = entregadosHoy * tarifa;
    document.getElementById('rep-cobro-hoy').textContent = `$${cobroHoy.toFixed(2)}`;
    document.getElementById('rep-sub-hoy').textContent = `${entregadosHoy} paquetes entregados hoy × $${tarifa.toFixed(2)}`;

    // Cálculo Acumulado Semanal simulado de Lunes a Sábado
    const dias = [
        { dia: 'Lunes', fecha: '2026-11-24', asig: 20, ent: 19, rech: 1, pagado: true },
        { dia: 'Martes', fecha: '2026-11-25', asig: 22, ent: 21, rech: 1, pagado: true },
        { dia: 'Miércoles', fecha: '2026-11-26', asig: 18, ent: 18, rech: 0, pagado: true },
        { dia: 'Jueves', fecha: '2026-11-27', asig: 24, ent: 23, rech: 1, pagado: true },
        { dia: 'Viernes', fecha: '2026-11-28', asig: 21, ent: 20, rech: 1, pagado: true },
        { dia: 'Sábado (Hoy)', fecha: '2026-11-29', asig: asignadosHoy || 10, ent: entregadosHoy || 7, rech: rechazadosHoy || 1, pagado: false }
    ];

    let totAsigSem = 0;
    let totEntSem = 0;
    let totRechSem = 0;
    let totPagaSem = 0;

    const tbody = document.getElementById('tabla-corte-semanal-body');
    tbody.innerHTML = '';

    dias.forEach(d => {
        totAsigSem += d.asig;
        totEntSem += d.ent;
        totRechSem += d.rech;
        const pagaDia = d.ent * tarifa;
        totPagaSem += pagaDia;
        const efDia = d.asig > 0 ? ((d.ent / d.asig) * 100).toFixed(1) : 0;

        const tr = document.createElement('tr');
        tr.className = 'hover:bg-white/5 transition-colors';
        tr.innerHTML = `
            <td class="py-3 px-4 font-bold text-white flex items-center space-x-2">
                <i class="fa-regular fa-calendar-check text-cyan-400"></i>
                <span>${d.dia}</span>
            </td>
            <td class="py-3 px-4 text-slate-400 font-mono text-[11px]">${d.fecha}</td>
            <td class="py-3 px-4 text-center font-mono font-bold text-slate-300">${d.asig}</td>
            <td class="py-3 px-4 text-center font-mono font-black text-emerald-400">${d.ent}</td>
            <td class="py-3 px-4 text-center font-mono font-bold text-rose-400">${d.rech}</td>
            <td class="py-3 px-4 text-center font-mono font-bold text-sky-300">${efDia}%</td>
            <td class="py-3 px-4 text-right font-mono text-slate-300">$${tarifa.toFixed(2)}</td>
            <td class="py-3 px-4 text-right font-mono font-black text-emerald-400">$${pagaDia.toFixed(2)}</td>
            <td class="py-3 px-4 text-center">
                ${d.pagado 
                    ? '<span class="text-[10px] bg-emerald-500/20 text-emerald-300 border border-emerald-400/30 px-2 py-0.5 rounded-full font-bold">Liquidado</span>' 
                    : '<span class="text-[10px] bg-cyan-500/20 text-cyan-300 border border-cyan-400/30 px-2 py-0.5 rounded-full font-bold">En Curso</span>'}
            </td>
        `;
        tbody.appendChild(tr);
    });

    // Totales Semanales
    const efGlobal = totAsigSem > 0 ? ((totEntSem / totAsigSem) * 100).toFixed(1) : '95.0';
    document.getElementById('rep-acumulado-semana').textContent = `$${totPagaSem.toLocaleString('es-MX', { minimumFractionDigits: 2 })}`;
    document.getElementById('rep-efectividad-pct').textContent = `${efGlobal}%`;
    document.getElementById('rep-total-entregados-semana').textContent = totEntSem;
    document.getElementById('rep-rechazos-semana').textContent = `${totRechSem} rechazos en la semana`;

    document.getElementById('tfoot-entregados').textContent = totEntSem;
    document.getElementById('tfoot-rechazos').textContent = totRechSem;
    document.getElementById('tfoot-efectividad').textContent = `${efGlobal}%`;
    document.getElementById('tfoot-total-pagar').textContent = `$${totPagaSem.toLocaleString('es-MX', { minimumFractionDigits: 2 })}`;
}

// =======================================================
// 5. MIS PAQUETES EN RUTA (PORTAL DEL REPARTIDOR)
// =======================================================
function renderizarMisPaquetesRuta() {
    const tbody = document.getElementById('tabla-mis-paquetes-body');
    if (!tbody) return;

    tbody.innerHTML = '';
    const idUsuario = usuarioActual.id_usuario;

    // Solo paquetes del repartidor activo
    const misPks = listaPaquetesGlobal.filter(p => p.id_repartidor === idUsuario);

    if (misPks.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="7" class="py-8 text-center text-slate-400">
                    <i class="fa-solid fa-box-open text-2xl text-slate-600 block mb-2"></i>
                    No tienes paquetes asignados en tu ruta en este momento.
                </td>
            </tr>
        `;
        return;
    }

    misPks.forEach(p => {
        const tr = document.createElement('tr');
        tr.className = 'hover:bg-white/5 transition-colors';

        // Badge de agencia
        let badgeAgencia = '<span class="text-[10px] bg-cyan-500/20 text-cyan-300 px-2 py-0.5 rounded-full font-bold">BDO</span>';
        if (p.agencia === 'Juquila') badgeAgencia = '<span class="text-[10px] bg-emerald-500/20 text-emerald-300 px-2 py-0.5 rounded-full font-bold">Juquila</span>';
        if (p.agencia === 'Biker') badgeAgencia = '<span class="text-[10px] bg-sky-500/20 text-sky-300 px-2 py-0.5 rounded-full font-bold">Biker</span>';

        // Badge de estado
        let badgeEstado = '<span class="text-[10px] bg-cyan-500/20 text-cyan-300 px-2 py-0.5 rounded-full font-bold">En Ruta</span>';
        if (p.estado_paquete === 'ENTREGADO') badgeEstado = '<span class="text-[10px] bg-emerald-500/20 text-emerald-400 px-2 py-0.5 rounded-full font-bold"><i class="fa-solid fa-check mr-1"></i>Entregado</span>';
        if (p.estado_paquete === 'RECHAZADO') badgeEstado = '<span class="text-[10px] bg-rose-500/20 text-rose-300 px-2 py-0.5 rounded-full font-bold"><i class="fa-solid fa-xmark mr-1"></i>Rechazado</span>';

        tr.innerHTML = `
            <td class="py-3 px-3 font-mono font-bold text-cyan-300">${p.codigo_guia}</td>
            <td class="py-3 px-3 font-mono text-[11px] text-slate-300">${p.etiqueta_ruta || '#DC211_64'}</td>
            <td class="py-3 px-3">${badgeAgencia}</td>
            <td class="py-3 px-3 font-bold text-white">${p.destinatario}</td>
            <td class="py-3 px-3 text-slate-400 text-[11px]">${p.direccion_entrega}</td>
            <td class="py-3 px-3 text-center">${badgeEstado}</td>
            <td class="py-3 px-3 text-center">
                ${p.estado_paquete !== 'ENTREGADO' && p.estado_paquete !== 'RECHAZADO' ? `
                    <div class="flex items-center justify-center space-x-1.5">
                        <button onclick="marcarEntregadoDirecto(${p.id_paquete}, '${p.codigo_guia}')" class="bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold px-2.5 py-1 rounded-lg text-[10px] flex items-center space-x-1 shadow transition-all">
                            <i class="fa-solid fa-check"></i>
                            <span>Entregar</span>
                        </button>
                        <button onclick="abrirReporteRechazoGuia('${p.codigo_guia}')" class="bg-rose-600/80 hover:bg-rose-600 text-white font-bold px-2.5 py-1 rounded-lg text-[10px] flex items-center space-x-1 shadow transition-all">
                            <i class="fa-solid fa-xmark"></i>
                            <span>Rechazar</span>
                        </button>
                    </div>
                ` : '<span class="text-[11px] text-slate-500 italic">Completado</span>'}
            </td>
        `;
        tbody.appendChild(tr);
    });
}

async function marcarEntregadoDirecto(idPaquete, guia) {
    reproducirBeepEntrega();
    try {
        const resp = await fetch(`${API_BASE_URL}/paquetes/${idPaquete}/estatus`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ nuevo_estado: 'ENTREGADO' })
        });
        if (resp.ok) {
            mostrarToast(`¡Guía [${guia}] marcada como ENTREGADA!`, 'success');
        }
    } catch (e) {}

    // Actualizar en memoria local
    const p = listaPaquetesGlobal.find(x => x.id_paquete === idPaquete || x.codigo_guia === guia);
    if (p) {
        p.estado_paquete = 'ENTREGADO';
        p.fecha_entrega = new Date().toISOString();
    }
    calcularMetricasLocales();
    actualizarBadgesGlobales();
    actualizarVistaNominaRepartidor();
    renderizarMisPaquetesRuta();
    renderizarBodegaReasignacion();
}

function abrirReporteRechazoGuia(guia) {
    navegarModulo('reportar-rechazo');
    const input = document.getElementById('input-rechazo-guia');
    if (input) input.value = guia;
}

// =======================================================
// 6. REGISTRO DE RECHAZOS (REPARTIDOR & ADMIN)
// =======================================================
async function ejecutarReporteRechazo(e) {
    e.preventDefault();
    const guia = document.getElementById('input-rechazo-guia').value.trim().toUpperCase();
    const motivo = document.getElementById('select-rechazo-motivo').value;
    const obs = document.getElementById('textarea-rechazo-obs').value.trim();
    const motivoFinal = obs ? `${motivo} (${obs})` : motivo;

    reproducirBeepRechazo();

    try {
        const resp = await fetch(`${API_BASE_URL}/paquetes/${guia}/rechazar`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                motivo_incidencia: motivoFinal,
                id_usuario: usuarioActual.id_usuario
            })
        });
        if (resp.ok) {
            mostrarToast(`Guía [${guia}] rechazada e ingresada a BODEGA CENTRAL`, 'success');
        }
    } catch (err) {}

    // Actualizar en lista local
    const p = listaPaquetesGlobal.find(x => x.codigo_guia === guia);
    if (p) {
        p.estado_paquete = 'RECHAZADO';
        p.motivo_incidencia = motivoFinal;
        p.fecha_rechazo = new Date().toISOString();
    } else {
        // Si no existía, registrarlo como rechazado de la agencia correspondiente
        listaPaquetesGlobal.unshift({
            id_paquete: Date.now(),
            codigo_guia: guia,
            etiqueta_ruta: '#DC211_99',
            hub_estacion: 'SMX2',
            agencia: 'Juquila',
            destinatario: 'Cliente Notificado',
            direccion_entrega: 'Domicilio en Zona Chalco / Ixtapaluca',
            codigo_postal: '56643',
            zona: 'Chalco Centro',
            id_repartidor: usuarioActual.id_usuario,
            nombre_repartidor: usuarioActual.nombre_completo,
            estado_paquete: 'RECHAZADO',
            motivo_incidencia: motivoFinal,
            fecha_ingreso: new Date().toISOString(),
            fecha_rechazo: new Date().toISOString(),
            reasignado: 0
        });
    }

    document.getElementById('input-rechazo-guia').value = '';
    document.getElementById('textarea-rechazo-obs').value = '';

    calcularMetricasLocales();
    actualizarBadgesGlobales();
    actualizarVistaNominaRepartidor();
    renderizarMisPaquetesRuta();
    renderizarBodegaReasignacion();
    mostrarToast(`Guía [${guia}] resguardada en Bodega para reasignación`, 'success');
}

// =======================================================
// 7. RECEPCIÓN Y DESPACHO POR AGENCIAS (BIKER, JUQUILA, BDO)
// =======================================================
function cargarSelectoresAgencias() {
    const selectLoteRep = document.getElementById('lote-repartidor');
    const selectIndivRep = document.getElementById('scan-indiv-repartidor');
    if (!selectLoteRep || !selectIndivRep) return;

    selectLoteRep.innerHTML = '<option value="">Dejar en Bodega Central (Sin asignar todavía)</option>';
    selectIndivRep.innerHTML = '<option value="">Dejar en Bodega</option>';

    const reps = listaRepartidoresGlobal.length > 0 ? listaRepartidoresGlobal : personalUsuariosLocal.filter(u => u.rol === 'REPARTIDOR');

    reps.forEach(r => {
        const nombre = r.nombre_completo || `${r.nombre} ${r.apellidos}`;
        const optText = `${r.matricula_empleado} - ${nombre} (${r.agencia_asignada || 'Juquila'})`;

        const opt1 = document.createElement('option');
        opt1.value = r.id_usuario;
        opt1.textContent = optText;
        selectLoteRep.appendChild(opt1);

        const opt2 = document.createElement('option');
        opt2.value = r.id_usuario;
        opt2.textContent = optText;
        selectIndivRep.appendChild(opt2);
    });
}

function renderizarResumenAgencias() {
    calcularMetricasLocales();

    // BIKER
    const bik = agenciasResumenGlobal['Biker'] || { total: 0, en_ruta: 0, entregados: 0, en_bodega: 0 };
    document.getElementById('badge-biker-total').textContent = `${bik.total} paq`;
    document.getElementById('stat-biker-ruta').textContent = bik.en_ruta;
    document.getElementById('stat-biker-entregados').textContent = bik.entregados;
    document.getElementById('stat-biker-bodega').textContent = bik.en_bodega;

    // JUQUILA
    const juq = agenciasResumenGlobal['Juquila'] || { total: 0, en_ruta: 0, entregados: 0, en_bodega: 0 };
    document.getElementById('badge-juquila-total').textContent = `${juq.total} paq`;
    document.getElementById('stat-juquila-ruta').textContent = juq.en_ruta;
    document.getElementById('stat-juquila-entregados').textContent = juq.entregados;
    document.getElementById('stat-juquila-bodega').textContent = juq.en_bodega;

    // BDO
    const bdo = agenciasResumenGlobal['BDO'] || { total: 0, en_ruta: 0, entregados: 0, en_bodega: 0 };
    document.getElementById('badge-bdo-total').textContent = `${bdo.total} paq`;
    document.getElementById('stat-bdo-ruta').textContent = bdo.en_ruta;
    document.getElementById('stat-bdo-entregados').textContent = bdo.entregados;
    document.getElementById('stat-bdo-bodega').textContent = bdo.en_bodega;
}

async function ejecutarIngresoLoteAgencia(e) {
    e.preventDefault();
    const agencia = document.getElementById('lote-agencia').value;
    const cantidad = parseInt(document.getElementById('lote-cantidad').value) || 34;
    const zona = document.getElementById('lote-zona').value;
    const idRep = document.getElementById('lote-repartidor').value ? parseInt(document.getElementById('lote-repartidor').value) : null;

    try {
        const resp = await fetch(`${API_BASE_URL}/paquetes/lote`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ agencia, cantidad, zona, id_repartidor: idRep })
        });
        const data = await resp.json();
        if (data.ok) {
            mostrarToast(data.mensaje, 'success');
        }
    } catch (err) {}

    // Generar en memoria local
    const pfx = agencia === 'Juquila' ? 'JUQ' : (agencia === 'Biker' ? 'BIK' : 'BDO');
    const baseId = Date.now() % 100000;
    const estadoIni = idRep ? 'ASIGNADO' : 'EN_BODEGA';

    let repObj = null;
    if (idRep) {
        repObj = personalUsuariosLocal.find(u => u.id_usuario === idRep) || listaRepartidoresGlobal.find(u => u.id_usuario === idRep);
    }

    for (let i = 1; i <= cantidad; i++) {
        listaPaquetesGlobal.unshift({
            id_paquete: Date.now() + i,
            codigo_guia: `ML-${pfx}-${baseId}-${i.toString().padStart(3, '0')}`,
            etiqueta_ruta: `#${pfx.substring(0, 2).toUpperCase()}${i.toString().padStart(2, '0')}_${baseId % 100}`,
            hub_estacion: 'SMX2',
            agencia: agencia,
            destinatario: `Cliente Destino ${agencia} #${i}`,
            direccion_entrega: `Calle Principal #${i * 8 + 4}, Col. Centro`,
            codigo_postal: '56530',
            zona: zona,
            id_repartidor: idRep,
            nombre_repartidor: repObj ? `${repObj.nombre} ${repObj.apellidos}` : null,
            estado_paquete: estadoIni,
            motivo_incidencia: null,
            fecha_ingreso: new Date().toISOString(),
            reasignado: 0
        });
    }

    calcularMetricasLocales();
    actualizarBadgesGlobales();
    renderizarResumenAgencias();
    renderizarBodegaReasignacion();
    renderizarMisPaquetesRuta();
    mostrarToast(`Se ingresaron ${cantidad} paquetes de la Agencia ${agencia} (${estadoIni})`, 'success');
}

async function ejecutarIngresoIndividual(e) {
    e.preventDefault();
    const guia = document.getElementById('scan-indiv-guia').value.trim().toUpperCase();
    const etiqueta = document.getElementById('scan-indiv-etiqueta').value.trim();
    const agencia = document.getElementById('scan-indiv-agencia').value;
    const idRep = document.getElementById('scan-indiv-repartidor').value ? parseInt(document.getElementById('scan-indiv-repartidor').value) : null;
    const destinatario = document.getElementById('scan-indiv-destinatario').value.trim();
    const direccion = document.getElementById('scan-indiv-direccion').value.trim();
    const cp = document.getElementById('scan-indiv-cp').value.trim();

    reproducirBeepEntrega();

    try {
        const resp = await fetch(`${API_BASE_URL}/paquetes`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                codigo_guia: guia,
                etiqueta_ruta: etiqueta,
                agencia,
                id_repartidor: idRep,
                destinatario,
                direccion_entrega: direccion,
                codigo_postal: cp,
                zona: 'Chalco / Ixtapaluca'
            })
        });
        const data = await resp.json();
        if (data.ok) mostrarToast(data.mensaje, 'success');
    } catch (err) {}

    const estadoIni = idRep ? 'ASIGNADO' : 'EN_BODEGA';
    let repObj = idRep ? personalUsuariosLocal.find(u => u.id_usuario === idRep) : null;

    listaPaquetesGlobal.unshift({
        id_paquete: Date.now(),
        codigo_guia: guia,
        etiqueta_ruta: etiqueta,
        hub_estacion: 'SMX2',
        agencia,
        destinatario,
        direccion_entrega: direccion,
        codigo_postal: cp,
        zona: 'Chalco / Ixtapaluca',
        id_repartidor: idRep,
        nombre_repartidor: repObj ? `${repObj.nombre} ${repObj.apellidos}` : null,
        estado_paquete: estadoIni,
        motivo_incidencia: null,
        fecha_ingreso: new Date().toISOString(),
        reasignado: 0
    });

    document.getElementById('scan-indiv-guia').value = '';
    document.getElementById('scan-indiv-destinatario').value = '';
    document.getElementById('scan-indiv-direccion').value = '';

    calcularMetricasLocales();
    actualizarBadgesGlobales();
    renderizarResumenAgencias();
    renderizarBodegaReasignacion();
    renderizarMisPaquetesRuta();
    mostrarToast(`Paquete [${guia}] ingresado en Agencia ${agencia}`, 'success');
}

// =======================================================
// 8. BODEGA CENTRAL & REASIGNACIÓN DE RECHAZADOS (SEGUNDO DÍA)
// =======================================================
function renderizarBodegaReasignacion() {
    const tbody = document.getElementById('tabla-bodega-rechazados-body');
    if (!tbody) return;

    tbody.innerHTML = '';
    // Paquetes en bodega o rechazados
    const paquetesBodega = listaPaquetesGlobal.filter(p => 
        ['RECHAZADO', 'NO_ENTREGADO', 'EN_BODEGA'].includes(p.estado_paquete)
    );

    if (paquetesBodega.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="7" class="py-8 text-center text-slate-400">
                    <i class="fa-solid fa-circle-check text-2xl text-emerald-400 block mb-2"></i>
                    No hay paquetes retenidos o rechazados en bodega actualmente.
                </td>
            </tr>
        `;
        return;
    }

    paquetesBodega.forEach(p => {
        const tr = document.createElement('tr');
        tr.className = 'hover:bg-white/5 transition-colors';

        let badgeAgencia = '<span class="text-[10px] bg-cyan-500/20 text-cyan-300 px-2 py-0.5 rounded-full font-bold">BDO</span>';
        if (p.agencia === 'Juquila') badgeAgencia = '<span class="text-[10px] bg-emerald-500/20 text-emerald-300 px-2 py-0.5 rounded-full font-bold">Juquila</span>';
        if (p.agencia === 'Biker') badgeAgencia = '<span class="text-[10px] bg-sky-500/20 text-sky-300 px-2 py-0.5 rounded-full font-bold">Biker</span>';

        let badgeEstado = '<span class="text-[10px] bg-amber-500/20 text-amber-300 px-2 py-0.5 rounded-full font-bold">En Almacén</span>';
        if (p.estado_paquete === 'RECHAZADO') {
            badgeEstado = '<span class="text-[10px] bg-rose-500/20 text-rose-300 border border-rose-400/30 px-2 py-0.5 rounded-full font-bold"><i class="fa-solid fa-triangle-exclamation mr-1"></i>Rechazado en Ruta</span>';
        }

        tr.innerHTML = `
            <td class="py-3 px-3 font-mono font-bold text-amber-300">
                ${p.codigo_guia}
                ${p.reasignado > 0 ? '<span class="text-[9px] bg-sky-900 text-sky-200 px-1 rounded ml-1">2do Intento</span>' : ''}
            </td>
            <td class="py-3 px-3">${badgeAgencia}</td>
            <td class="py-3 px-3">
                <span class="font-bold text-white block">${p.destinatario}</span>
                <span class="text-[11px] text-slate-400 block">${p.direccion_entrega}</span>
            </td>
            <td class="py-3 px-3 text-slate-300 text-xs">
                ${p.nombre_repartidor || '<span class="text-slate-500 italic">Sin chofer asignado</span>'}
            </td>
            <td class="py-3 px-3 text-rose-300 text-[11px] max-w-xs">
                ${p.motivo_incidencia || 'Recibido en almacén / Listo para primer despacho'}
            </td>
            <td class="py-3 px-3 text-center">${badgeEstado}</td>
            <td class="py-3 px-3 text-center">
                <button onclick="abrirModalReasignar(${p.id_paquete}, '${p.codigo_guia}', '${p.destinatario}')" 
                    class="bg-amber-500 hover:bg-amber-400 text-slate-950 font-black px-3 py-1.5 rounded-xl text-xs flex items-center space-x-1 shadow transition-all mx-auto">
                    <i class="fa-solid fa-arrows-rotate"></i>
                    <span>Mandar a Ruta</span>
                </button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

function abrirModalReasignar(idPaquete, guia, destinatario) {
    document.getElementById('reasignar-paquete-id').value = idPaquete;
    document.getElementById('reasignar-paquete-guia').value = guia;
    document.getElementById('reasignar-paquete-destinatario').value = destinatario;

    const select = document.getElementById('reasignar-select-repartidor');
    select.innerHTML = '';
    const reps = listaRepartidoresGlobal.length > 0 ? listaRepartidoresGlobal : personalUsuariosLocal.filter(u => u.rol === 'REPARTIDOR');

    reps.forEach(r => {
        const opt = document.createElement('option');
        opt.value = r.id_usuario;
        const nombre = r.nombre_completo || `${r.nombre} ${r.apellidos}`;
        opt.textContent = `${r.matricula_empleado} - ${nombre} (${r.agencia_asignada || 'Juquila'})`;
        select.appendChild(opt);
    });

    document.getElementById('modal-reasignar-paquete').classList.remove('hidden');
}

function cerrarModalReasignar() {
    document.getElementById('modal-reasignar-paquete').classList.add('hidden');
}

async function ejecutarReasignacionBodega(e) {
    e.preventDefault();
    const idPaquete = document.getElementById('reasignar-paquete-id').value;
    const guia = document.getElementById('reasignar-paquete-guia').value;
    const idRep = parseInt(document.getElementById('reasignar-select-repartidor').value);

    try {
        const resp = await fetch(`${API_BASE_URL}/paquetes/${idPaquete}/reasignar`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id_repartidor: idRep })
        });
        const data = await resp.json();
        if (data.ok) mostrarToast(data.mensaje, 'success');
    } catch (err) {}

    // Actualizar en memoria local
    const p = listaPaquetesGlobal.find(x => x.id_paquete == idPaquete || x.codigo_guia === guia);
    const repObj = personalUsuariosLocal.find(u => u.id_usuario === idRep) || listaRepartidoresGlobal.find(u => u.id_usuario === idRep);

    if (p) {
        p.id_repartidor = idRep;
        p.nombre_repartidor = repObj ? `${repObj.nombre} ${repObj.apellidos}` : 'Repartidor Asignado';
        p.estado_paquete = 'EN_RUTA';
        p.reasignado = (p.reasignado || 0) + 1;
    }

    cerrarModalReasignar();
    calcularMetricasLocales();
    actualizarBadgesGlobales();
    renderizarBodegaReasignacion();
    renderizarMisPaquetesRuta();
    mostrarToast(`Paquete [${guia}] reasignado a nueva ruta para segundo intento`, 'success');
}

// =======================================================
// 9. ALTA Y GESTIÓN DE PERSONAL & CUENTAS (SOLO ADMIN)
// =======================================================
function renderizarDirectorioPersonal() {
    const tbody = document.getElementById('tabla-personal-body');
    if (!tbody) return;

    tbody.innerHTML = '';
    const personal = personalUsuariosLocal;

    personal.forEach(u => {
        const tr = document.createElement('tr');
        tr.className = 'hover:bg-white/5 transition-colors';

        let badgeAgencia = '<span class="text-[10px] bg-cyan-500/20 text-cyan-300 px-2 py-0.5 rounded-full font-bold">BDO</span>';
        if (u.agencia_asignada === 'Juquila') badgeAgencia = '<span class="text-[10px] bg-emerald-500/20 text-emerald-300 px-2 py-0.5 rounded-full font-bold">Juquila</span>';
        if (u.agencia_asignada === 'Biker') badgeAgencia = '<span class="text-[10px] bg-sky-500/20 text-sky-300 px-2 py-0.5 rounded-full font-bold">Biker</span>';

        tr.innerHTML = `
            <td class="py-3 px-3 font-mono font-bold text-cyan-400">${u.matricula_empleado}</td>
            <td class="py-3 px-3 font-bold text-white">${u.nombre} ${u.apellidos}</td>
            <td class="py-3 px-3 text-slate-300 font-mono text-[11px]">${u.email}</td>
            <td class="py-3 px-3 text-slate-400">${u.telefono || 'Sin teléfono'}</td>
            <td class="py-3 px-3">${badgeAgencia}</td>
            <td class="py-3 px-3">
                <span class="text-[10px] font-bold ${u.rol === 'ADMINISTRADOR' ? 'text-purple-400' : (u.rol === 'OPERADOR' ? 'text-sky-400' : 'text-emerald-400')}">
                    ${u.rol}
                </span>
            </td>
            <td class="py-3 px-3 text-right font-mono font-bold text-emerald-400">$${parseFloat(u.tarifa_paquete || 18.0).toFixed(2)}</td>
            <td class="py-3 px-3 text-center">
                <span class="text-[10px] bg-emerald-500/20 text-emerald-300 border border-emerald-400/30 px-2 py-0.5 rounded-full font-bold">Activo</span>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

function abrirModalNuevoRepartidor() {
    document.getElementById('modal-nuevo-repartidor').classList.remove('hidden');
}

function cerrarModalNuevoRepartidor() {
    document.getElementById('modal-nuevo-repartidor').classList.add('hidden');
}

async function guardarNuevoUsuarioAdmin(e) {
    e.preventDefault();
    const matricula = document.getElementById('admin-reg-matricula').value.trim().toUpperCase();
    const agencia = document.getElementById('admin-reg-agencia').value;
    const nombre = document.getElementById('admin-reg-nombre').value.trim();
    const apellidos = document.getElementById('admin-reg-apellidos').value.trim();
    const email = document.getElementById('admin-reg-email').value.trim().toLowerCase();
    const telefono = document.getElementById('admin-reg-telefono').value.trim();
    const tarifa = parseFloat(document.getElementById('admin-reg-tarifa').value) || 18.0;
    const password = document.getElementById('admin-reg-password').value;

    try {
        const resp = await fetch(`${API_BASE_URL}/usuarios`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                matricula_empleado: matricula,
                nombre,
                apellidos,
                email,
                telefono,
                id_rol: 3,
                tarifa_paquete: tarifa,
                agencia_asignada: agencia,
                password
            })
        });
        const data = await resp.json();
        if (data.ok) mostrarToast(data.mensaje, 'success');
    } catch (err) {}

    // Registrar en memoria local
    const nuevoU = {
        id_usuario: personalUsuariosLocal.length + 1,
        matricula_empleado: matricula,
        nombre,
        apellidos,
        email,
        telefono,
        rol: 'REPARTIDOR',
        tarifa_paquete: tarifa,
        agencia_asignada: agencia,
        activo: 1
    };

    personalUsuariosLocal.push(nuevoU);
    listaRepartidoresGlobal.push(nuevoU);

    cerrarModalNuevoRepartidor();
    renderizarDirectorioPersonal();
    cargarSelectRepartidoresNomina();
    cargarSelectoresAgencias();
    mostrarToast(`Cuenta [${matricula}] creada exitosamente para Agencia ${agencia}`, 'success');
}

// =======================================================
// 10. GRÁFICAS DE FINANZAS & TABLA GENERAL (ADMIN)
// =======================================================
function renderizarGraficas() {
    // 1. Gráfica de Barras
    const ctxBar = document.getElementById('chart-comisiones')?.getContext('2d');
    if (ctxBar) {
        if (chartComisionesInstance) chartComisionesInstance.destroy();
        chartComisionesInstance = new Chart(ctxBar, {
            type: 'bar',
            data: {
                labels: ['Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov'],
                datasets: [
                    {
                        label: 'Paquetes Entregados',
                        data: [1420, 1580, 1890, 2150, 2480, 2710],
                        backgroundColor: '#00d2ff',
                        borderRadius: 8
                    },
                    {
                        label: 'Comisiones ($ MXN)',
                        data: [28400, 31600, 37800, 43000, 49600, 54200],
                        backgroundColor: 'rgba(56, 189, 248, 0.35)',
                        borderRadius: 8
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { labels: { color: '#94a3b8', font: { size: 11 } } }
                },
                scales: {
                    x: { ticks: { color: '#64748b' }, grid: { display: false } },
                    y: { ticks: { color: '#64748b' }, grid: { color: 'rgba(255,255,255,0.05)' } }
                }
            }
        });
    }

    // 2. Gráfica Donut
    const ctxDonut = document.getElementById('chart-who-keeps-what')?.getContext('2d');
    if (ctxDonut) {
        if (chartDonutInstance) chartDonutInstance.destroy();
        chartDonutInstance = new Chart(ctxDonut, {
            type: 'doughnut',
            data: {
                labels: ['Entregados', 'En Ruta', 'Rechazados'],
                datasets: [{
                    data: [84, 12, 4],
                    backgroundColor: ['#00d2ff', '#38bdf8', '#f43f5e'],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '75%',
                plugins: { legend: { display: false } }
            }
        });
    }
}

function renderizarTablaPayouts() {
    const tbody = document.getElementById('tabla-agent-payouts-body');
    if (!tbody) return;

    tbody.innerHTML = '';
    const repartidores = personalUsuariosLocal.filter(u => u.rol === 'REPARTIDOR');

    repartidores.forEach(r => {
        const tarifa = r.tarifa_paquete || 18.0;
        const pks = listaPaquetesGlobal.filter(p => p.id_repartidor === r.id_usuario);
        const ent = pks.filter(p => p.estado_paquete === 'ENTREGADO').length;
        const asig = pks.length;
        const rech = pks.filter(p => p.estado_paquete === 'RECHAZADO').length;
        const aCobrar = ent * tarifa;
        const ef = asig > 0 ? ((ent / asig) * 100).toFixed(1) : (ent > 0 ? '100.0' : '0.0');

        const tr = document.createElement('tr');
        tr.className = 'hover:bg-white/5 transition-colors';
        tr.innerHTML = `
            <td class="py-3 px-3 font-bold text-white flex items-center space-x-2">
                <div class="w-7 h-7 rounded-full bg-cyan-500/20 text-cyan-300 flex items-center justify-center text-[10px] font-black">
                    ${r.nombre[0]}${r.apellidos[0]}
                </div>
                <div>
                    <span>${r.nombre} ${r.apellidos}</span>
                    <span class="text-[10px] text-slate-400 block">${r.matricula_empleado}</span>
                </div>
            </td>
            <td class="py-3 px-3">
                <span class="text-[10px] font-bold ${r.agencia_asignada === 'Juquila' ? 'text-emerald-300' : (r.agencia_asignada === 'Biker' ? 'text-sky-300' : 'text-cyan-300')}">
                    ${r.agencia_asignada || 'BDO'}
                </span>
            </td>
            <td class="py-3 px-3 text-center font-mono font-bold">${ent} / ${asig}</td>
            <td class="py-3 px-3 text-center font-mono font-black text-sky-300">${ef}%</td>
            <td class="py-3 px-3 text-right font-mono text-slate-300">$${tarifa.toFixed(2)}</td>
            <td class="py-3 px-3 text-right font-mono font-black text-emerald-400">$${aCobrar.toFixed(2)}</td>
            <td class="py-3 px-3 text-center">
                <span class="text-[10px] bg-cyan-500/20 text-cyan-300 border border-cyan-400/30 px-2 py-0.5 rounded-full font-bold">Por Liquidar</span>
            </td>
            <td class="py-3 px-3 text-center">
                <button onclick="auditarChoferDesdeAdmin(${r.id_usuario})" class="glass-pill hover:bg-cyan-500 hover:text-slate-950 px-2.5 py-1 rounded-lg text-[10px] font-bold transition-all">
                    Ver Nómina
                </button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

function auditarChoferDesdeAdmin(idRepartidor) {
    repartidorSeleccionadoNominaId = idRepartidor;
    navegarModulo('nomina-repartidor');
    const select = document.getElementById('select-repartidor-nomina');
    if (select) select.value = idRepartidor;
    actualizarVistaNominaRepartidor();
}

function filtrarCortesPills(tipo) {
    mostrarToast(`Filtro aplicado: ${tipo}`, 'info');
}

function liquidarTodosPendientes() {
    mostrarToast('Todos los cortes de nómina pendientes han sido liquidados.', 'success');
}

// =======================================================
// 11. INVENTARIO & ASISTENCIA GENERAL (ADMIN)
// =======================================================
function renderizarTablaInventario() {
    const tbody = document.getElementById('tabla-paquetes-inventario-body');
    if (!tbody) return;

    tbody.innerHTML = '';
    const filtroAg = document.getElementById('filtro-agencia-inventario')?.value || 'TODAS';
    const filtroEst = document.getElementById('filtro-estado-inventario')?.value || 'TODOS';

    let paquetes = listaPaquetesGlobal;
    if (filtroAg !== 'TODAS') {
        paquetes = paquetes.filter(p => p.agencia && p.agencia.toUpperCase() === filtroAg.toUpperCase());
    }
    if (filtroEst !== 'TODOS') {
        paquetes = paquetes.filter(p => p.estado_paquete === filtroEst);
    }

    paquetes.forEach(p => {
        const tr = document.createElement('tr');
        tr.className = 'hover:bg-white/5 transition-colors';

        tr.innerHTML = `
            <td class="py-3 px-3 font-mono font-bold text-cyan-300">${p.codigo_guia}</td>
            <td class="py-3 px-3 font-bold text-slate-300">${p.agencia || 'BDO'}</td>
            <td class="py-3 px-3">
                <span class="font-bold text-white block">${p.destinatario}</span>
                <span class="text-[11px] text-slate-400 block">${p.direccion_entrega}</span>
            </td>
            <td class="py-3 px-3 text-slate-400">${p.zona}</td>
            <td class="py-3 px-3 text-slate-300">${p.nombre_repartidor || '<span class="italic text-slate-500">En Bodega</span>'}</td>
            <td class="py-3 px-3 text-center font-bold text-xs">
                ${p.estado_paquete === 'ENTREGADO' ? '<span class="text-emerald-400">Entregado</span>' : (p.estado_paquete === 'RECHAZADO' ? '<span class="text-rose-400">Rechazado</span>' : '<span class="text-cyan-300">En Tránsito</span>')}
            </td>
            <td class="py-3 px-3 text-center">
                <span class="text-[10px] text-slate-500 font-mono">${p.etiqueta_ruta || '#DC211_64'}</span>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

function filtrarPaquetes() {
    renderizarTablaInventario();
}

function cargarAsistenciaDiaria() {
    const tbody = document.getElementById('tabla-asistencia-body');
    if (!tbody) return;

    tbody.innerHTML = '';
    const personal = personalUsuariosLocal.filter(u => u.rol === 'REPARTIDOR');

    personal.forEach(u => {
        const tr = document.createElement('tr');
        tr.className = 'hover:bg-white/5 transition-colors';
        tr.innerHTML = `
            <td class="py-3 px-3 font-bold text-white">${u.nombre} ${u.apellidos}</td>
            <td class="py-3 px-3 font-mono text-cyan-400">${u.matricula_empleado}</td>
            <td class="py-3 px-3 font-bold text-slate-300">${u.agencia_asignada || 'Juquila'}</td>
            <td class="py-3 px-3 font-mono text-slate-300">07:50:00</td>
            <td class="py-3 px-3 text-center">
                <span class="text-[10px] bg-emerald-500/20 text-emerald-300 border border-emerald-400/30 px-2 py-0.5 rounded-full font-bold">Presente</span>
            </td>
            <td class="py-3 px-3 text-slate-400 text-xs">Puntual en patio de carga</td>
            <td class="py-3 px-3 text-center">
                <button onclick="mostrarToast('Asistencia registrada', 'success')" class="text-xs bg-slate-800 hover:bg-slate-700 px-2 py-1 rounded text-cyan-400">
                    <i class="fa-solid fa-clock"></i>
                </button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

function buscarGuiaGlobal(q) {
    if (!q) {
        renderizarTablaInventario();
        return;
    }
    const term = q.toUpperCase();
    const match = listaPaquetesGlobal.find(p => p.codigo_guia.toUpperCase().includes(term));
    if (match) {
        mostrarToast(`Guía encontrada: [${match.codigo_guia}] - Estado: ${match.estado_paquete}`, 'info');
    }
}

// =======================================================
// 12. EXPORTAR A EXCEL (CSV CON UTF-8 BOM) & RECIBO
// =======================================================
function exportarCSVGlobal() {
    let csv = '\uFEFF'; // BOM para que Excel abra UTF-8 con tildes y caracteres en español correctamente
    csv += 'ID,Guia Mercado Libre,Agencia,Etiqueta Ruta,Destinatario,Direccion,CP,Zona,Repartidor,Estado,Motivo Incidencia,Fecha Ingreso\n';

    listaPaquetesGlobal.forEach(p => {
        const fila = [
            p.id_paquete,
            `"${p.codigo_guia}"`,
            `"${p.agencia || 'BDO'}"`,
            `"${p.etiqueta_ruta || '#DC211_64'}"`,
            `"${p.destinatario || ''}"`,
            `"${p.direccion_entrega || ''}"`,
            `"${p.codigo_postal || '56530'}"`,
            `"${p.zona || ''}"`,
            `"${p.nombre_repartidor || 'En Bodega'}"`,
            `"${p.estado_paquete}"`,
            `"${(p.motivo_incidencia || '').replace(/"/g, '""')}"`,
            `"${p.fecha_ingreso || ''}"`
        ];
        csv += fila.join(',') + '\n';
    });

    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `Reporte_Logistica_MercadoLibre_BDO_${new Date().toISOString().slice(0, 10)}.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    mostrarToast('Reporte exportado exitosamente a Excel (CSV con UTF-8 BOM)', 'success');
}

function imprimirReciboNominaSemanal() {
    let rep = listaRepartidoresGlobal.find(r => r.id_usuario === repartidorSeleccionadoNominaId) || personalUsuariosLocal[2];
    const tarifa = parseFloat(rep.tarifa_paquete || 20.0);
    const entregados = 108;
    const rechazos = 4;
    const subtotal = entregados * tarifa;

    document.getElementById('recibo-fecha').textContent = new Date().toLocaleDateString('es-MX', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });
    document.getElementById('recibo-repartidor').textContent = rep.nombre_completo || `${rep.nombre} ${rep.apellidos}`;
    document.getElementById('recibo-matricula').textContent = rep.matricula_empleado;
    document.getElementById('recibo-entregados').textContent = entregados;
    document.getElementById('recibo-tarifa').textContent = `$${tarifa.toFixed(2)}`;
    document.getElementById('recibo-subtotal').textContent = `$${subtotal.toLocaleString('es-MX', { minimumFractionDigits: 2 })}`;
    document.getElementById('recibo-rechazos').textContent = rechazos;
    document.getElementById('recibo-total-pagado').textContent = `$${subtotal.toLocaleString('es-MX', { minimumFractionDigits: 2 })} MXN`;

    window.print();
}

// =======================================================
// 13. EFECTOS SONOROS (WEB AUDIO API) & NOTIFICACIONES
// =======================================================
function reproducirBeepEntrega() {
    try {
        const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.type = 'sine';
        osc.frequency.setValueAtTime(1760, audioCtx.currentTime); // Tono A6 agudo
        gain.gain.setValueAtTime(0.12, audioCtx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.18);
        osc.start();
        osc.stop(audioCtx.currentTime + 0.18);
    } catch (e) {}
}

function reproducirBeepRechazo() {
    try {
        const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.type = 'sawtooth';
        osc.frequency.setValueAtTime(320, audioCtx.currentTime);
        gain.gain.setValueAtTime(0.15, audioCtx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.25);
        osc.start();
        osc.stop(audioCtx.currentTime + 0.25);
    } catch (e) {}
}

function mostrarToast(mensaje, tipo = 'info') {
    const toast = document.getElementById('toast-notificacion');
    const msg = document.getElementById('toast-mensaje');
    const ico = document.getElementById('toast-icono');

    if (!toast || !msg) return;

    msg.textContent = mensaje;
    if (tipo === 'success') {
        ico.innerHTML = '<i class="fa-solid fa-circle-check text-emerald-400"></i>';
        toast.className = 'fixed bottom-6 right-6 z-50 glass-panel px-5 py-3 rounded-2xl shadow-2xl flex items-center space-x-3 text-xs font-bold border border-emerald-400/40 bg-slate-950/90 text-white';
    } else if (tipo === 'error') {
        ico.innerHTML = '<i class="fa-solid fa-circle-xmark text-rose-400"></i>';
        toast.className = 'fixed bottom-6 right-6 z-50 glass-panel px-5 py-3 rounded-2xl shadow-2xl flex items-center space-x-3 text-xs font-bold border border-rose-400/40 bg-slate-950/90 text-white';
    } else {
        ico.innerHTML = '<i class="fa-solid fa-circle-info text-cyan-400"></i>';
        toast.className = 'fixed bottom-6 right-6 z-50 glass-panel px-5 py-3 rounded-2xl shadow-2xl flex items-center space-x-3 text-xs font-bold border border-cyan-400/40 bg-slate-950/90 text-white';
    }

    toast.classList.remove('hidden');
    setTimeout(() => {
        toast.classList.add('hidden');
    }, 4000);
}
