"""
=============================================================================
SISTEMA DE GESTIÓN LOGÍSTICA DE PAQUETES MERCADO LIBRE
Y CONTROL OPERATIVO DE REPARTIDORES
Tecnológico de Estudios Superiores de Ixtapaluca (TESI)
Empresa: BDO Soluciones Efectivas | Zoquiapan, Ixtapaluca
Residente: Gil Matias David Eduardo (Matrícula: 202219822)
=============================================================================
Servidor de Aplicación Full-Stack (Frontend estático + API REST + SQLite)
Listo para ejecución en Windows con Python 3.11
Soporta Agencias (Biker, Juquila, BDO), Gestión de Rechazados en Bodega,
Reasignación de Rutas, Creación de Usuarios por Admin y Nómina Semanal.
=============================================================================
"""

import http.server
import socketserver
import json
import sqlite3
import os
import sys
import hashlib
import urllib.parse
from datetime import datetime, date

# Asegurar codificación UTF-8 en consola de Windows
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

PORT = 5000
DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logistica.db')
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'frontend')

def hash_password(pwd: str) -> str:
    """Hash SHA-256 seguro para contraseñas de usuarios"""
    return hashlib.sha256(pwd.encode('utf-8')).hexdigest()

def init_database():
    """Inicializa y migra la base de datos relacional SQLite con tablas e información semilla"""
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()

    # 1. Roles
    cur.execute('''
    CREATE TABLE IF NOT EXISTS roles (
        id_rol INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre_rol TEXT UNIQUE NOT NULL,
        descripcion TEXT
    )
    ''')

    # 2. Usuarios
    cur.execute('''
    CREATE TABLE IF NOT EXISTS usuarios (
        id_usuario INTEGER PRIMARY KEY AUTOINCREMENT,
        matricula_empleado TEXT UNIQUE NOT NULL,
        nombre TEXT NOT NULL,
        apellidos TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        telefono TEXT,
        id_rol INTEGER NOT NULL,
        tarifa_paquete REAL NOT NULL DEFAULT 18.00,
        agencia_asignada TEXT DEFAULT 'BDO',
        activo INTEGER DEFAULT 1,
        created_at TEXT DEFAULT (datetime('now', 'localtime')),
        FOREIGN KEY (id_rol) REFERENCES roles (id_rol)
    )
    ''')

    # 3. Asistencia
    cur.execute('''
    CREATE TABLE IF NOT EXISTS asistencia (
        id_asistencia INTEGER PRIMARY KEY AUTOINCREMENT,
        id_usuario INTEGER NOT NULL,
        fecha TEXT NOT NULL,
        hora_entrada TEXT,
        hora_salida TEXT,
        estado TEXT NOT NULL DEFAULT 'PRESENTE',
        observaciones TEXT,
        created_at TEXT DEFAULT (datetime('now', 'localtime')),
        UNIQUE(id_usuario, fecha),
        FOREIGN KEY (id_usuario) REFERENCES usuarios (id_usuario)
    )
    ''')

    # 4. Paquetes
    cur.execute('''
    CREATE TABLE IF NOT EXISTS paquetes (
        id_paquete INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo_guia TEXT UNIQUE NOT NULL,
        remitente TEXT DEFAULT 'Mercado Libre Fulfillment',
        destinatario TEXT NOT NULL,
        direccion_entrega TEXT NOT NULL,
        codigo_postal TEXT NOT NULL,
        zona TEXT NOT NULL,
        id_repartidor INTEGER,
        estado_paquete TEXT NOT NULL DEFAULT 'EN_BODEGA',
        motivo_incidencia TEXT,
        agencia TEXT NOT NULL DEFAULT 'BDO',
        etiqueta_ruta TEXT DEFAULT '#DC211_64',
        hub_estacion TEXT DEFAULT 'SMX2',
        fecha_ingreso TEXT DEFAULT (datetime('now', 'localtime')),
        fecha_entrega TEXT,
        fecha_rechazo TEXT,
        reasignado INTEGER DEFAULT 0,
        FOREIGN KEY (id_repartidor) REFERENCES usuarios (id_usuario)
    )
    ''')

    # 5. Bitácora de Movimientos
    cur.execute('''
    CREATE TABLE IF NOT EXISTS bitacora_movimientos (
        id_bitacora INTEGER PRIMARY KEY AUTOINCREMENT,
        id_paquete INTEGER NOT NULL,
        estado_anterior TEXT,
        estado_nuevo TEXT NOT NULL,
        id_usuario INTEGER NOT NULL,
        motivo TEXT,
        fecha_movimiento TEXT DEFAULT (datetime('now', 'localtime')),
        FOREIGN KEY (id_paquete) REFERENCES paquetes (id_paquete),
        FOREIGN KEY (id_usuario) REFERENCES usuarios (id_usuario)
    )
    ''')

    # 6. Cortes de Caja y Liquidación
    cur.execute('''
    CREATE TABLE IF NOT EXISTS cortes_caja (
        id_corte INTEGER PRIMARY KEY AUTOINCREMENT,
        id_repartidor INTEGER NOT NULL,
        fecha_corte TEXT NOT NULL,
        total_asignados INTEGER NOT NULL DEFAULT 0,
        total_entregados INTEGER NOT NULL DEFAULT 0,
        total_rechazados INTEGER NOT NULL DEFAULT 0,
        total_no_entregados INTEGER NOT NULL DEFAULT 0,
        tarifa_aplicada REAL NOT NULL DEFAULT 18.00,
        subtotal_entregas REAL NOT NULL DEFAULT 0.00,
        bono_adicional REAL NOT NULL DEFAULT 0.00,
        descuentos REAL NOT NULL DEFAULT 0.00,
        total_pagar REAL NOT NULL DEFAULT 0.00,
        estado_pago TEXT NOT NULL DEFAULT 'PAGADO',
        observaciones TEXT,
        id_administrador INTEGER NOT NULL,
        created_at TEXT DEFAULT (datetime('now', 'localtime')),
        UNIQUE(id_repartidor, fecha_corte),
        FOREIGN KEY (id_repartidor) REFERENCES usuarios (id_usuario),
        FOREIGN KEY (id_administrador) REFERENCES usuarios (id_usuario)
    )
    ''')

    # Migración de columnas si la base de datos ya existía previamente
    cur.execute('PRAGMA table_info(paquetes)')
    cols_p = [c[1] for c in cur.fetchall()]
    if 'agencia' not in cols_p:
        cur.execute("ALTER TABLE paquetes ADD COLUMN agencia TEXT DEFAULT 'BDO'")
    if 'etiqueta_ruta' not in cols_p:
        cur.execute("ALTER TABLE paquetes ADD COLUMN etiqueta_ruta TEXT DEFAULT '#DC211_64'")
    if 'hub_estacion' not in cols_p:
        cur.execute("ALTER TABLE paquetes ADD COLUMN hub_estacion TEXT DEFAULT 'SMX2'")
    if 'fecha_rechazo' not in cols_p:
        cur.execute("ALTER TABLE paquetes ADD COLUMN fecha_rechazo TEXT")
    if 'reasignado' not in cols_p:
        cur.execute("ALTER TABLE paquetes ADD COLUMN reasignado INTEGER DEFAULT 0")

    cur.execute('PRAGMA table_info(usuarios)')
    cols_u = [c[1] for c in cur.fetchall()]
    if 'agencia_asignada' not in cols_u:
        cur.execute("ALTER TABLE usuarios ADD COLUMN agencia_asignada TEXT DEFAULT 'BDO'")

    # Roles iniciales
    cur.execute('INSERT OR IGNORE INTO roles (id_rol, nombre_rol, descripcion) VALUES (1, "ADMINISTRADOR", "Control general, cortes y administración")')
    cur.execute('INSERT OR IGNORE INTO roles (id_rol, nombre_rol, descripcion) VALUES (2, "OPERADOR", "Recepción en bodega y despacho")')
    cur.execute('INSERT OR IGNORE INTO roles (id_rol, nombre_rol, descripcion) VALUES (3, "REPARTIDOR", "Ruta de entrega última milla")')

    # Usuarios iniciales (Contraseña: Admin1234#)
    pwd = hash_password("Admin1234#")
    cur.execute('''
    INSERT OR IGNORE INTO usuarios (id_usuario, matricula_empleado, nombre, apellidos, email, password_hash, telefono, id_rol, tarifa_paquete, agencia_asignada, activo)
    VALUES (1, 'ADM-001', 'David Eduardo', 'Gil Matias', 'admin@bdo.com.mx', ?, '5512345678', 1, 0.00, 'BDO', 1)
    ''', (pwd,))
    cur.execute('''
    INSERT OR IGNORE INTO usuarios (id_usuario, matricula_empleado, nombre, apellidos, email, password_hash, telefono, id_rol, tarifa_paquete, agencia_asignada, activo)
    VALUES (2, 'OPE-001', 'Carlos', 'Mendoza Ramos', 'operador@bdo.com.mx', ?, '5523456789', 2, 0.00, 'BDO', 1)
    ''', (pwd,))
    cur.execute('''
    INSERT OR IGNORE INTO usuarios (id_usuario, matricula_empleado, nombre, apellidos, email, password_hash, telefono, id_rol, tarifa_paquete, agencia_asignada, activo)
    VALUES (3, 'REP-001', 'Alejandro', 'Torres López', 'repartidor1@bdo.com.mx', ?, '5534567890', 3, 20.00, 'Juquila', 1)
    ''', (pwd,))
    cur.execute('''
    INSERT OR IGNORE INTO usuarios (id_usuario, matricula_empleado, nombre, apellidos, email, password_hash, telefono, id_rol, tarifa_paquete, agencia_asignada, activo)
    VALUES (4, 'REP-002', 'Jorge Luis', 'Pérez Morales', 'repartidor2@bdo.com.mx', ?, '5545678901', 3, 18.00, 'Biker', 1)
    ''', (pwd,))
    cur.execute('''
    INSERT OR IGNORE INTO usuarios (id_usuario, matricula_empleado, nombre, apellidos, email, password_hash, telefono, id_rol, tarifa_paquete, agencia_asignada, activo)
    VALUES (5, 'REP-003', 'Manuel', 'Reyes Flores', 'repartidor3@bdo.com.mx', ?, '5556789012', 3, 18.00, 'BDO', 1)
    ''', (pwd,))

    hoy = date.today().isoformat()
    # Asistencia semilla
    cur.execute('INSERT OR IGNORE INTO asistencia (id_usuario, fecha, hora_entrada, estado, observaciones) VALUES (3, ?, "07:50:00", "PRESENTE", "Puntual en patio de carga")', (hoy,))
    cur.execute('INSERT OR IGNORE INTO asistencia (id_usuario, fecha, hora_entrada, estado, observaciones) VALUES (4, ?, "08:15:00", "RETARDO", "Tráfico en autopista Méx-Puebla")', (hoy,))
    cur.execute('INSERT OR IGNORE INTO asistencia (id_usuario, fecha, hora_entrada, estado, observaciones) VALUES (5, ?, "07:45:00", "PRESENTE", "Asignado a zona Zoquiapan")', (hoy,))

    # Paquetes semilla con Agencias (Biker, Juquila, BDO) y datos reales de la foto
    paquetes_semilla = [
        # 1. Paquete exacto de la foto de Mercado Libre subida por el residente
        ('47785072515', 'Mercado Libre Fulfillment FCD02', 'Diego Andrés (ANDRESDIEGO20220824122348)', 'Calle Lirios 5, Col. Jardines de San Marcos, Chalco', '56643', 'Chalco / Jardines de San Marcos', 3, 'EN_RUTA', None, 'Juquila', '#DC211_64', 'SMX2', hoy + ' 07:30:00', None, None, 0),
        # 2. Entregado hoy por Repartidor 1 (Alejandro)
        ('ML-MX-9823019283-A', 'Fulfillment Tepotzotlán SMX2', 'Roberto Sánchez Cruz', 'Av. Cuauhtémoc Mz 14 Lt 5, Col. Centro', '56530', 'Ixtapaluca Centro', 3, 'ENTREGADO', None, 'Juquila', '#DC211_65', 'SMX2', hoy + ' 08:30:00', hoy + ' 13:45:00', None, 0),
        # 3. Entregado hoy por Repartidor 1
        ('ML-MX-4729103847-B', 'Fulfillment Tepotzotlán SMX2', 'María del Carmen Luna', 'Calle Zaragoza #45, Bo. San Pedro', '56530', 'Ixtapaluca Centro', 3, 'ENTREGADO', None, 'BDO', '#DC212_10', 'SMX2', hoy + ' 08:30:00', hoy + ' 14:10:00', None, 0),
        # 4. Rechazado por Repartidor 1 (Ahora en bodega para reasignar el día de mañana)
        ('ML-MX-6372819024-C', 'Mercado Libre Oficial', 'Fernando Aguilar Bravo', 'Calle Hidalgo Mz 2 Lt 8, Col. San Francisco', '56530', 'Ixtapaluca Centro', 3, 'RECHAZADO', 'Cliente no reconoció la compra y rechazó recibir el producto', 'Juquila', '#DC211_80', 'SMX2', hoy + ' 08:30:00', None, hoy + ' 12:20:00', 0),
        # 5. En ruta con Repartidor 2 (Jorge Luis Pérez - Agencia Biker)
        ('ML-BIK-1928374650-D', 'Xiaomi Store ML', 'Gerardo Hinojosa Peñaloza', 'Circuito San Jerónimo #12, Los Héroes', '56560', 'Ayotla', 4, 'EN_RUTA', None, 'Biker', '#BK-091_22', 'SMX2', hoy + ' 09:00:00', None, None, 0),
        # 6. Entregado hoy por Repartidor 2 (Agencia Biker)
        ('ML-BIK-7788990011-G', 'Samsung Oficial ML', 'Eduardo Bautista Morales', 'Calle Morelos #88, Col. Tlalpizahuac', '56570', 'Tlalpizahuac', 4, 'ENTREGADO', None, 'Biker', '#BK-091_23', 'SMX2', hoy + ' 09:15:00', hoy + ' 14:30:00', None, 0),
        # 7. Rechazado en Bodega (No entregado ayer por domicilio cerrado, listo para que el Admin lo reasigne)
        ('ML-MX-5511223344-F', 'Samsung Store ML', 'Karla Beatriz Morales', 'Av. San Buenaventura #102', '56535', 'San Buenaventura', 3, 'RECHAZADO', 'Domicilio cerrado - No contestaron teléfono de contacto (1er intento)', 'BDO', '#DC213_04', 'SMX2', hoy + ' 07:00:00', None, hoy + ' 13:10:00', 0),
        # 8. En Bodega Central (Llegaron hoy de la Agencia Juquila - Sin asignar)
        ('ML-JUQ-8273649102-E', 'Fulfillment Tepotzotlán SMX2', 'Patricia Velázquez', 'Carr. Federal Méx-Pue km 31, Zoquiapan', '56530', 'Zoquiapan', None, 'EN_BODEGA', None, 'Juquila', '#JUQ-110_01', 'SMX2', hoy + ' 07:15:00', None, None, 0),
        # 9. En Bodega Central (Llegaron hoy de la Agencia Biker - Sin asignar)
        ('ML-BIK-3344556677-H', 'Apple Reseller ML', 'Alejandra Jiménez Ruiz', 'Av. Acozac #30, Los Álamos', '56530', 'Ixtapaluca', None, 'EN_BODEGA', None, 'Biker', '#BK-092_01', 'SMX2', hoy + ' 07:20:00', None, None, 0),
        # 10. En Bodega Central (Llegaron hoy de la Agencia BDO - Sin asignar)
        ('ML-BDO-9900112233-I', 'Mercado Envíos Extra', 'Mauricio Cordero', 'Calle Palma #14, San Marcos Huixtoco', '56640', 'Chalco', None, 'EN_BODEGA', None, 'BDO', '#BDO-201_01', 'SMX2', hoy + ' 07:25:00', None, None, 0),
    ]

    for p in paquetes_semilla:
        cur.execute('''
        INSERT OR REPLACE INTO paquetes (
            codigo_guia, remitente, destinatario, direccion_entrega, codigo_postal, zona,
            id_repartidor, estado_paquete, motivo_incidencia, agencia, etiqueta_ruta,
            hub_estacion, fecha_ingreso, fecha_entrega, fecha_rechazo, reasignado
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', p)

    conn.commit()
    conn.close()
    print("[OK] [SQLITE] Base de datos 'logistica.db' inicializada y migrada exitosamente.")

class RequestHandler(http.server.SimpleHTTPRequestHandler):
    """Manejador HTTP que combina servidor de archivos estáticos y API REST"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=FRONTEND_DIR, **kwargs)

    def _send_json(self, status_code, data):
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, PATCH, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, PATCH, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        if not path.startswith('/api/'):
            # Servir frontend estático
            return super().do_GET()

        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        try:
            if path == '/api/health':
                return self._send_json(200, {
                    'ok': True,
                    'sistema': 'Sistema Web de Gestión Logística de Paquetes Mercado Libre y Control Operativo de Repartidores',
                    'institucion': 'TESI - Tecnológico de Estudios Superiores de Ixtapaluca',
                    'residente': 'David Eduardo Gil Matias',
                    'agencias_soportadas': ['Biker', 'Juquila', 'BDO'],
                    'status': 'OPERACIONAL',
                    'timestamp': datetime.now().isoformat()
                })

            elif path == '/api/dashboard/metricas':
                hoy = date.today().isoformat()
                # Métricas globales de paquetes
                cur.execute('''
                    SELECT 
                        COUNT(*) as total_paquetes,
                        SUM(CASE WHEN estado_paquete = 'EN_BODEGA' THEN 1 ELSE 0 END) as en_bodega,
                        SUM(CASE WHEN estado_paquete = 'ASIGNADO' THEN 1 ELSE 0 END) as asignados,
                        SUM(CASE WHEN estado_paquete = 'EN_RUTA' THEN 1 ELSE 0 END) as en_ruta,
                        SUM(CASE WHEN estado_paquete = 'ENTREGADO' THEN 1 ELSE 0 END) as entregados,
                        SUM(CASE WHEN estado_paquete = 'RECHAZADO' THEN 1 ELSE 0 END) as rechazados,
                        SUM(CASE WHEN estado_paquete = 'NO_ENTREGADO' THEN 1 ELSE 0 END) as no_entregados
                    FROM paquetes
                ''')
                pk_row = dict(cur.fetchone())
                total = pk_row['total_paquetes'] or 0
                entregados = pk_row['entregados'] or 0
                rechazados = pk_row['rechazados'] or 0
                efectividad = round((entregados / (entregados + rechazados) * 100), 1) if (entregados + rechazados) > 0 else 100.0
                pk_row['efectividad_porcentaje'] = efectividad

                # Desglose por Agencia (Biker, Juquila, BDO)
                agencias = ['Biker', 'Juquila', 'BDO']
                agencias_resumen = {}
                for ag in agencias:
                    cur.execute('''
                        SELECT 
                            COUNT(*) as total,
                            SUM(CASE WHEN estado_paquete = 'EN_BODEGA' THEN 1 ELSE 0 END) as en_bodega,
                            SUM(CASE WHEN estado_paquete IN ('ASIGNADO', 'EN_RUTA') THEN 1 ELSE 0 END) as en_ruta,
                            SUM(CASE WHEN estado_paquete = 'ENTREGADO' THEN 1 ELSE 0 END) as entregados,
                            SUM(CASE WHEN estado_paquete IN ('RECHAZADO', 'NO_ENTREGADO') THEN 1 ELSE 0 END) as rechazados
                        FROM paquetes
                        WHERE UPPER(agencia) = UPPER(?)
                    ''', (ag,))
                    r = dict(cur.fetchone())
                    tot_ag = r['total'] or 0
                    ent_ag = r['entregados'] or 0
                    rech_ag = r['rechazados'] or 0
                    ef_ag = round((ent_ag / (ent_ag + rech_ag) * 100), 1) if (ent_ag + rech_ag) > 0 else 100.0
                    r['efectividad'] = ef_ag
                    agencias_resumen[ag] = r

                # Asistencia repartidores
                cur.execute('''
                    SELECT 
                        COUNT(DISTINCT u.id_usuario) as total_repartidores,
                        SUM(CASE WHEN a.estado = 'PRESENTE' THEN 1 ELSE 0 END) as presentes,
                        SUM(CASE WHEN a.estado = 'RETARDO' THEN 1 ELSE 0 END) as retardos,
                        SUM(CASE WHEN a.estado = 'FALTA' THEN 1 ELSE 0 END) as faltas
                    FROM usuarios u
                    LEFT JOIN asistencia a ON u.id_usuario = a.id_usuario AND a.fecha = ?
                    WHERE u.id_rol = 3 AND u.activo = 1
                ''', (hoy,))
                asist_row = dict(cur.fetchone())

                # Rendimiento por repartidor con % efectividad
                cur.execute('''
                    SELECT 
                        u.id_usuario,
                        (u.nombre || ' ' || u.apellidos) as repartidor,
                        u.matricula_empleado,
                        u.tarifa_paquete,
                        u.agencia_asignada,
                        COALESCE(a.estado, 'SIN_REGISTRO') as estado_asistencia,
                        COUNT(p.id_paquete) as total_asignados,
                        SUM(CASE WHEN p.estado_paquete = 'ENTREGADO' THEN 1 ELSE 0 END) as entregados,
                        SUM(CASE WHEN p.estado_paquete IN ('RECHAZADO', 'NO_ENTREGADO') THEN 1 ELSE 0 END) as rechazados,
                        SUM(CASE WHEN p.estado_paquete IN ('ASIGNADO', 'EN_RUTA') THEN 1 ELSE 0 END) as en_ruta
                    FROM usuarios u
                    LEFT JOIN asistencia a ON u.id_usuario = a.id_usuario AND a.fecha = ?
                    LEFT JOIN paquetes p ON u.id_usuario = p.id_repartidor
                    WHERE u.id_rol = 3 AND u.activo = 1
                    GROUP BY u.id_usuario
                    ORDER BY total_asignados DESC
                ''', (hoy,))
                rendimiento = []
                for r in cur.fetchall():
                    item = dict(r)
                    ent = item['entregados'] or 0
                    rech = item['rechazados'] or 0
                    asig = item['total_asignados'] or 0
                    ef = round((ent / (ent + rech) * 100), 1) if (ent + rech) > 0 else (100.0 if ent > 0 else 0.0)
                    item['efectividad_porcentaje'] = ef
                    item['cobro_estimado_hoy'] = round(ent * float(item['tarifa_paquete'] or 18.0), 2)
                    rendimiento.append(item)

                return self._send_json(200, {
                    'ok': True,
                    'fecha': hoy,
                    'paquetes': pk_row,
                    'agencias': agencias_resumen,
                    'asistencia': asist_row,
                    'rendimiento': rendimiento
                })

            elif path == '/api/agencias/resumen':
                agencias = ['Biker', 'Juquila', 'BDO']
                resumen = {}
                for ag in agencias:
                    cur.execute('''
                        SELECT 
                            COUNT(*) as total,
                            SUM(CASE WHEN estado_paquete = 'EN_BODEGA' THEN 1 ELSE 0 END) as en_bodega,
                            SUM(CASE WHEN estado_paquete IN ('ASIGNADO', 'EN_RUTA') THEN 1 ELSE 0 END) as en_ruta,
                            SUM(CASE WHEN estado_paquete = 'ENTREGADO' THEN 1 ELSE 0 END) as entregados,
                            SUM(CASE WHEN estado_paquete IN ('RECHAZADO', 'NO_ENTREGADO') THEN 1 ELSE 0 END) as rechazados
                        FROM paquetes
                        WHERE UPPER(agencia) = UPPER(?)
                    ''', (ag,))
                    r = dict(cur.fetchone())
                    resumen[ag] = r
                return self._send_json(200, {'ok': True, 'agencias': resumen})

            elif path == '/api/bodega/rechazados':
                # Paquetes en bodega pendientes de reasignar o rechazados
                cur.execute('''
                    SELECT p.*, (u.nombre || ' ' || u.apellidos) as nombre_repartidor_previo, u.matricula_empleado
                    FROM paquetes p
                    LEFT JOIN usuarios u ON p.id_repartidor = u.id_usuario
                    WHERE p.estado_paquete IN ('RECHAZADO', 'NO_ENTREGADO', 'EN_BODEGA')
                    ORDER BY p.id_paquete DESC
                ''')
                paquetes_bodega = [dict(r) for r in cur.fetchall()]
                return self._send_json(200, {
                    'ok': True,
                    'total': len(paquetes_bodega),
                    'paquetes': paquetes_bodega
                })

            elif path == '/api/paquetes':
                filtro_estado = query.get('estado', [None])[0]
                filtro_agencia = query.get('agencia', [None])[0]
                filtro_repartidor = query.get('id_repartidor', [None])[0]
                busqueda = query.get('busqueda', [None])[0]

                sql = '''
                    SELECT p.*, (u.nombre || ' ' || u.apellidos) as nombre_repartidor, u.matricula_empleado
                    FROM paquetes p
                    LEFT JOIN usuarios u ON p.id_repartidor = u.id_usuario
                    WHERE 1=1
                '''
                params = []
                if filtro_estado and filtro_estado != 'TODOS':
                    sql += ' AND p.estado_paquete = ?'
                    params.append(filtro_estado)
                if filtro_agencia and filtro_agencia != 'TODAS':
                    sql += ' AND UPPER(p.agencia) = UPPER(?)'
                    params.append(filtro_agencia)
                if filtro_repartidor:
                    sql += ' AND p.id_repartidor = ?'
                    params.append(int(filtro_repartidor))
                if busqueda:
                    sql += ' AND (p.codigo_guia LIKE ? OR p.destinatario LIKE ? OR p.zona LIKE ? OR p.agencia LIKE ?)'
                    term = f'%{busqueda}%'
                    params.extend([term, term, term, term])

                sql += ' ORDER BY p.id_paquete DESC'
                cur.execute(sql, params)
                paquetes = [dict(r) for r in cur.fetchall()]
                return self._send_json(200, {'ok': True, 'total': len(paquetes), 'paquetes': paquetes})

            elif path.startswith('/api/paquetes/') and path.endswith('/historial'):
                id_pk = path.split('/')[3]
                cur.execute('SELECT p.*, (u.nombre || " " || u.apellidos) as nombre_repartidor FROM paquetes p LEFT JOIN usuarios u ON p.id_repartidor = u.id_usuario WHERE p.id_paquete = ? OR p.codigo_guia = ?', (id_pk, id_pk))
                p_row = cur.fetchone()
                if not p_row:
                    return self._send_json(404, {'ok': False, 'mensaje': 'Paquete no encontrado'})
                p_dict = dict(p_row)
                cur.execute('''
                    SELECT b.*, (u.nombre || ' ' || u.apellidos) as usuario_responsable, r.nombre_rol
                    FROM bitacora_movimientos b
                    JOIN usuarios u ON b.id_usuario = u.id_usuario
                    JOIN roles r ON u.id_rol = r.id_rol
                    WHERE b.id_paquete = ?
                    ORDER BY b.fecha_movimiento ASC
                ''', (p_dict['id_paquete'],))
                historial = [dict(r) for r in cur.fetchall()]
                return self._send_json(200, {'ok': True, 'paquete': p_dict, 'historial': historial})

            elif path == '/api/usuarios/repartidores-activos':
                hoy = date.today().isoformat()
                cur.execute('''
                    SELECT u.id_usuario, u.matricula_empleado, (u.nombre || ' ' || u.apellidos) as nombre_completo,
                           u.tarifa_paquete, u.telefono, u.agencia_asignada,
                           COALESCE(a.estado, 'SIN_REGISTRO') as estado_asistencia,
                           a.hora_entrada,
                           (SELECT COUNT(*) FROM paquetes p WHERE p.id_repartidor = u.id_usuario AND p.estado_paquete IN ('ASIGNADO', 'EN_RUTA')) as paquetes_en_ruta,
                           (SELECT COUNT(*) FROM paquetes p WHERE p.id_repartidor = u.id_usuario AND p.estado_paquete = 'ENTREGADO') as entregados_historico
                    FROM usuarios u
                    LEFT JOIN asistencia a ON u.id_usuario = a.id_usuario AND a.fecha = ?
                    WHERE u.id_rol = 3 AND u.activo = 1
                    ORDER BY u.nombre ASC
                ''', (hoy,))
                repartidores = [dict(r) for r in cur.fetchall()]
                return self._send_json(200, {'ok': True, 'fecha': hoy, 'repartidores': repartidores})

            elif path == '/api/usuarios':
                cur.execute('''
                    SELECT u.id_usuario, u.matricula_empleado, u.nombre, u.apellidos, u.email, u.telefono,
                           u.tarifa_paquete, u.agencia_asignada, u.activo, u.id_rol, r.nombre_rol, u.created_at
                    FROM usuarios u
                    JOIN roles r ON u.id_rol = r.id_rol
                    ORDER BY u.id_usuario DESC
                ''')
                usuarios = [dict(r) for r in cur.fetchall()]
                return self._send_json(200, {'ok': True, 'usuarios': usuarios})

            elif path == '/api/asistencia':
                fecha = query.get('fecha', [date.today().isoformat()])[0]
                cur.execute('''
                    SELECT a.*, (u.nombre || ' ' || u.apellidos) as nombre_empleado, u.matricula_empleado, r.nombre_rol, u.agencia_asignada
                    FROM asistencia a
                    JOIN usuarios u ON a.id_usuario = u.id_usuario
                    JOIN roles r ON u.id_rol = r.id_rol
                    WHERE a.fecha = ?
                    ORDER BY a.hora_entrada ASC
                ''', (fecha,))
                asistencias = [dict(r) for r in cur.fetchall()]
                return self._send_json(200, {'ok': True, 'fecha': fecha, 'registros': asistencias})

            elif path == '/api/cortes/calcular-preliminar':
                id_rep = query.get('id_repartidor', [None])[0]
                fecha = query.get('fecha', [date.today().isoformat()])[0]
                if not id_rep:
                    return self._send_json(400, {'ok': False, 'mensaje': 'id_repartidor es requerido'})

                cur.execute('SELECT id_usuario, matricula_empleado, (nombre || " " || apellidos) as nombre, tarifa_paquete, agencia_asignada FROM usuarios WHERE id_usuario = ?', (id_rep,))
                user = cur.fetchone()
                if not user:
                    return self._send_json(404, {'ok': False, 'mensaje': 'Repartidor no encontrado'})

                tarifa = float(user['tarifa_paquete'] or 18.0)

                cur.execute('''
                    SELECT 
                        COUNT(*) as total_asignados,
                        SUM(CASE WHEN estado_paquete = 'ENTREGADO' THEN 1 ELSE 0 END) as total_entregados,
                        SUM(CASE WHEN estado_paquete = 'RECHAZADO' THEN 1 ELSE 0 END) as total_rechazados,
                        SUM(CASE WHEN estado_paquete = 'NO_ENTREGADO' THEN 1 ELSE 0 END) as total_no_entregados,
                        SUM(CASE WHEN estado_paquete IN ('ASIGNADO', 'EN_RUTA') THEN 1 ELSE 0 END) as total_pendientes
                    FROM paquetes
                    WHERE id_repartidor = ?
                ''', (id_rep,))
                conteos = dict(cur.fetchone())
                entregados = conteos['total_entregados'] or 0
                subtotal = entregados * tarifa

                # Verificar si ya existe corte
                cur.execute('SELECT * FROM cortes_caja WHERE id_repartidor = ? AND fecha_corte = ?', (id_rep, fecha))
                corte_existente = cur.fetchone()

                return self._send_json(200, {
                    'ok': True,
                    'repartidor': dict(user),
                    'fecha_corte': fecha,
                    'tarifa': tarifa,
                    'metricas': conteos,
                    'subtotal_entregas': subtotal,
                    'corte_existente': dict(corte_existente) if corte_existente else None
                })

            elif path == '/api/cortes':
                cur.execute('''
                    SELECT c.*, (u.nombre || ' ' || u.apellidos) as nombre_repartidor, u.matricula_empleado, u.agencia_asignada,
                           (adm.nombre || ' ' || adm.apellidos) as nombre_administrador
                    FROM cortes_caja c
                    JOIN usuarios u ON c.id_repartidor = u.id_usuario
                    JOIN usuarios adm ON c.id_administrador = adm.id_usuario
                    ORDER BY c.id_corte DESC
                ''')
                cortes = [dict(r) for r in cur.fetchall()]
                return self._send_json(200, {'ok': True, 'cortes': cortes})

            else:
                return self._send_json(404, {'ok': False, 'mensaje': f'Ruta API [{path}] no encontrada'})

        finally:
            conn.close()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        content_length = int(self.headers.get('Content-Length', 0))
        body_raw = self.rfile.read(content_length).decode('utf-8')
        try:
            body = json.loads(body_raw) if body_raw else {}
        except Exception:
            body = {}

        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        try:
            if path == '/api/auth/login':
                identificador = (body.get('identificador') or '').strip()
                password = body.get('password') or ''

                if not identificador or not password:
                    return self._send_json(400, {'ok': False, 'mensaje': 'Identificador y contraseña obligatorios'})

                pwd_h = hash_password(password)

                cur.execute('''
                    SELECT u.*, r.nombre_rol
                    FROM usuarios u
                    JOIN roles r ON u.id_rol = r.id_rol
                    WHERE (u.email = ? OR u.matricula_empleado = ?) AND u.password_hash = ?
                ''', (identificador, identificador, pwd_h))
                user = cur.fetchone()

                if not user:
                    return self._send_json(401, {'ok': False, 'mensaje': 'Credenciales incorrectas (Usuario o contraseña no válidos)'})

                u_dict = dict(user)
                if not u_dict['activo']:
                    return self._send_json(403, {'ok': False, 'mensaje': 'Cuenta desactivada por administración'})

                return self._send_json(200, {
                    'ok': True,
                    'mensaje': 'Autenticación exitosa',
                    'token': f'Bearer_Token_TESI_{u_dict["id_usuario"]}_{datetime.now().timestamp()}',
                    'usuario': {
                        'id_usuario': u_dict['id_usuario'],
                        'matricula_empleado': u_dict['matricula_empleado'],
                        'nombre_completo': f"{u_dict['nombre']} {u_dict['apellidos']}",
                        'email': u_dict['email'],
                        'rol': u_dict['nombre_rol'],
                        'tarifa_paquete': u_dict['tarifa_paquete'],
                        'agencia_asignada': u_dict.get('agencia_asignada', 'BDO')
                    }
                })

            elif path == '/api/usuarios' or path == '/api/auth/registro':
                # Solo el Administrador crea usuarios desde la web
                matricula = (body.get('matricula_empleado') or '').strip().upper()
                nombre = (body.get('nombre') or '').strip()
                apellidos = (body.get('apellidos') or '').strip()
                email = (body.get('email') or '').strip().lower()
                password = body.get('password') or 'Admin1234#'
                id_rol = int(body.get('id_rol') or 3) # Default Repartidor
                if id_rol == 1:
                    id_rol = 3 # Forzar a rol Repartidor (solo existe un Admin)
                tarifa = float(body.get('tarifa_paquete') or 18.0)
                telefono = (body.get('telefono') or '').strip()
                agencia = (body.get('agencia_asignada') or 'BDO').strip()
                if agencia not in ['Biker', 'Juquila', 'BDO']:
                    agencia = 'BDO'

                if not matricula or not nombre or not email:
                    return self._send_json(400, {'ok': False, 'mensaje': 'Matrícula, nombre y correo son obligatorios'})

                pwd_h = hash_password(password)
                try:
                    cur.execute('''
                        INSERT INTO usuarios (matricula_empleado, nombre, apellidos, email, password_hash, telefono, id_rol, tarifa_paquete, agencia_asignada, activo)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                    ''', (matricula, nombre, apellidos, email, pwd_h, telefono, id_rol, tarifa, agencia))
                    conn.commit()
                    nuevo_id = cur.lastrowid
                    return self._send_json(201, {
                        'ok': True,
                        'mensaje': f'Usuario/Repartidor [{matricula}] registrado exitosamente en Agencia [{agencia}]',
                        'id_usuario': nuevo_id
                    })
                except sqlite3.IntegrityError:
                    return self._send_json(409, {'ok': False, 'mensaje': 'Ya existe un usuario con esta matrícula o correo'})

            elif path == '/api/paquetes/lote':
                # Recepción por Lote de Agencia (Biker, Juquila, BDO)
                agencia = (body.get('agencia') or 'BDO').strip()
                if agencia not in ['Biker', 'Juquila', 'BDO']:
                    agencia = 'BDO'
                cantidad = int(body.get('cantidad') or 0)
                if cantidad <= 0 or cantidad > 500:
                    return self._send_json(400, {'ok': False, 'mensaje': 'La cantidad debe ser entre 1 y 500 paquetes'})

                id_rep = body.get('id_repartidor')
                id_rep = int(id_rep) if id_rep else None
                zona = (body.get('zona') or 'Ixtapaluca Centro').strip()
                estado_ini = 'ASIGNADO' if id_rep else 'EN_BODEGA'

                # Generar prefijo según agencia
                prefijo_map = {'Biker': 'BIK', 'Juquila': 'JUQ', 'BDO': 'BDO'}
                pfx = prefijo_map.get(agencia, 'BDO')
                timestamp_base = int(datetime.now().timestamp()) % 1000000

                nuevos_paquetes = []
                for i in range(1, cantidad + 1):
                    codigo_guia = f"ML-{pfx}-{timestamp_base:06d}-{i:03d}"
                    etiqueta_ruta = f"#{pfx[:2].upper()}{i:02d}_{timestamp_base % 100}"
                    destinatario = f"Cliente Destino {agencia} #{i}"
                    direccion = f"Calle Principal #{i*10 + 2}, Col. Centro, CP 56530"

                    cur.execute('''
                        INSERT INTO paquetes (
                            codigo_guia, remitente, destinatario, direccion_entrega, codigo_postal, zona,
                            id_repartidor, estado_paquete, agencia, etiqueta_ruta, hub_estacion
                        ) VALUES (?, 'Mercado Libre Fulfillment FCD02', ?, ?, '56530', ?, ?, ?, ?, ?, 'SMX2')
                    ''', (codigo_guia, destinatario, direccion, zona, id_rep, estado_ini, agencia, etiqueta_ruta))
                    pk_id = cur.lastrowid
                    nuevos_paquetes.append(codigo_guia)

                    # Bitácora
                    cur.execute('''
                        INSERT INTO bitacora_movimientos (id_paquete, estado_anterior, estado_nuevo, id_usuario, motivo)
                        VALUES (?, NULL, ?, 1, ?)
                    ''', (pk_id, estado_ini, f'Recepción de lote de {cantidad} paquetes de Agencia {agencia}'))

                conn.commit()
                return self._send_json(201, {
                    'ok': True,
                    'mensaje': f'Se ingresaron exitosamente {cantidad} paquetes de la agencia {agencia} ({estado_ini})',
                    'cantidad': cantidad,
                    'agencia': agencia,
                    'estado': estado_ini,
                    'guia_muestra': nuevos_paquetes[0] if nuevos_paquetes else ''
                })

            elif path == '/api/paquetes':
                # Registro / Escaneo individual de guía Mercado Libre
                guia = (body.get('codigo_guia') or '').strip().upper()
                remitente = body.get('remitente') or 'Mercado Libre Fulfillment FCD02'
                destinatario = (body.get('destinatario') or '').strip()
                direccion = (body.get('direccion_entrega') or '').strip()
                cp = (body.get('codigo_postal') or '56530').strip()
                zona = (body.get('zona') or 'Ixtapaluca Centro').strip()
                agencia = (body.get('agencia') or 'BDO').strip()
                if agencia not in ['Biker', 'Juquila', 'BDO']:
                    agencia = 'BDO'
                etiqueta = (body.get('etiqueta_ruta') or '#DC211_64').strip()
                hub = (body.get('hub_estacion') or 'SMX2').strip()
                id_rep = body.get('id_repartidor')
                id_rep = int(id_rep) if id_rep else None

                if not guia or not destinatario or not direccion:
                    return self._send_json(400, {'ok': False, 'mensaje': 'El código de guía, destinatario y dirección son requeridos'})

                estado_ini = 'ASIGNADO' if id_rep else 'EN_BODEGA'

                try:
                    cur.execute('''
                        INSERT INTO paquetes (
                            codigo_guia, remitente, destinatario, direccion_entrega, codigo_postal, zona,
                            id_repartidor, estado_paquete, agencia, etiqueta_ruta, hub_estacion
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (guia, remitente, destinatario, direccion, cp, zona, id_rep, estado_ini, agencia, etiqueta, hub))
                    conn.commit()
                    pk_id = cur.lastrowid

                    cur.execute('''
                        INSERT INTO bitacora_movimientos (id_paquete, estado_anterior, estado_nuevo, id_usuario, motivo)
                        VALUES (?, NULL, ?, 1, ?)
                    ''', (pk_id, estado_ini, f'Recepción e ingreso de guía ML a Agencia {agencia}'))
                    conn.commit()

                    return self._send_json(201, {
                        'ok': True,
                        'mensaje': f'Paquete [{guia}] registrado exitosamente en Agencia {agencia} ({estado_ini})',
                        'id_paquete': pk_id,
                        'guia': guia
                    })
                except sqlite3.IntegrityError:
                    return self._send_json(409, {'ok': False, 'mensaje': f'La guía [{guia}] ya se encuentra registrada en el inventario'})

            elif path == '/api/asistencia':
                id_u = body.get('id_usuario')
                estado = body.get('estado') or 'PRESENTE'
                observaciones = body.get('observaciones') or ''
                fecha = body.get('fecha') or date.today().isoformat()
                hora = body.get('hora_entrada') or datetime.now().strftime('%H:%M:%S')

                cur.execute('''
                    INSERT INTO asistencia (id_usuario, fecha, hora_entrada, estado, observaciones)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(id_usuario, fecha) DO UPDATE SET
                        estado = excluded.estado,
                        hora_entrada = excluded.hora_entrada,
                        observaciones = excluded.observaciones
                ''', (id_u, fecha, hora, estado, observaciones))
                conn.commit()
                return self._send_json(200, {'ok': True, 'mensaje': f'Asistencia actualizada a [{estado}]'})

            elif path == '/api/cortes':
                # Guardar corte de caja
                id_rep = body.get('id_repartidor')
                fecha = body.get('fecha_corte') or date.today().isoformat()
                asig = int(body.get('total_asignados') or 0)
                entreg = int(body.get('total_entregados') or 0)
                rech = int(body.get('total_rechazados') or 0)
                no_ent = int(body.get('total_no_entregados') or 0)
                tarifa = float(body.get('tarifa_aplicada') or 18.0)
                subtot = entreg * tarifa
                bono = float(body.get('bono_adicional') or 0.0)
                desc = float(body.get('descuentos') or 0.0)
                total = max(0.0, subtot + bono - desc)
                obs = body.get('observaciones') or ''
                id_adm = int(body.get('id_administrador') or 1)

                cur.execute('''
                    INSERT INTO cortes_caja (
                        id_repartidor, fecha_corte, total_asignados, total_entregados, total_rechazados,
                        total_no_entregados, tarifa_aplicada, subtotal_entregas, bono_adicional,
                        descuentos, total_pagar, estado_pago, observaciones, id_administrador
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PAGADO', ?, ?)
                    ON CONFLICT(id_repartidor, fecha_corte) DO UPDATE SET
                        total_asignados = excluded.total_asignados,
                        total_entregados = excluded.total_entregados,
                        total_rechazados = excluded.total_rechazados,
                        total_no_entregados = excluded.total_no_entregados,
                        tarifa_aplicada = excluded.tarifa_aplicada,
                        subtotal_entregas = excluded.subtotal_entregas,
                        bono_adicional = excluded.bono_adicional,
                        descuentos = excluded.descuentos,
                        total_pagar = excluded.total_pagar,
                        observaciones = excluded.observaciones
                ''', (id_rep, fecha, asig, entreg, rech, no_ent, tarifa, subtot, bono, desc, total, obs, id_adm))
                conn.commit()

                return self._send_json(200, {
                    'ok': True,
                    'mensaje': f'Corte de caja liquidado exitosamente por ${total:,.2f} MXN',
                    'total_pagar': total
                })

            else:
                return self._send_json(404, {'ok': False, 'mensaje': 'Endpoint no encontrado'})

        except Exception as e:
            return self._send_json(500, {'ok': False, 'mensaje': f'Error en el servidor: {str(e)}'})
        finally:
            conn.close()

    def do_PATCH(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        content_length = int(self.headers.get('Content-Length', 0))
        body_raw = self.rfile.read(content_length).decode('utf-8')
        try:
            body = json.loads(body_raw) if body_raw else {}
        except Exception:
            body = {}

        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        try:
            # 1. Asignar paquete a repartidor
            if path.startswith('/api/paquetes/') and path.endswith('/asignar'):
                id_pk = path.split('/')[3]
                id_rep = body.get('id_repartidor')
                if not id_rep:
                    return self._send_json(400, {'ok': False, 'mensaje': 'id_repartidor es obligatorio'})

                cur.execute('SELECT * FROM paquetes WHERE id_paquete = ? OR codigo_guia = ?', (id_pk, id_pk))
                pk = cur.fetchone()
                if not pk:
                    return self._send_json(404, {'ok': False, 'mensaje': 'Paquete no encontrado'})

                cur.execute('SELECT (nombre || " " || apellidos) as nombre FROM usuarios WHERE id_usuario = ?', (id_rep,))
                rep = cur.fetchone()
                nombre_rep = rep['nombre'] if rep else 'Repartidor'

                cur.execute('UPDATE paquetes SET id_repartidor = ?, estado_paquete = "ASIGNADO" WHERE id_paquete = ?', (id_rep, pk['id_paquete']))
                cur.execute('INSERT INTO bitacora_movimientos (id_paquete, estado_anterior, estado_nuevo, id_usuario, motivo) VALUES (?, ?, "ASIGNADO", 1, ?)', (pk['id_paquete'], pk['estado_paquete'], f'Asignado a ruta con {nombre_rep}'))
                conn.commit()

                return self._send_json(200, {'ok': True, 'mensaje': f'Paquete asignado exitosamente a {nombre_rep}'})

            # 2. Reportar RECHAZO por repartidor (o escanear código de rechazado)
            elif path.startswith('/api/paquetes/') and path.endswith('/rechazar'):
                id_pk = path.split('/')[3]
                motivo = body.get('motivo_incidencia') or 'Cliente ausente en domicilio'
                id_usuario_reporta = body.get('id_usuario') or 1

                cur.execute('SELECT * FROM paquetes WHERE id_paquete = ? OR codigo_guia = ?', (id_pk, id_pk))
                pk = cur.fetchone()
                if not pk:
                    return self._send_json(404, {'ok': False, 'mensaje': 'Paquete no encontrado'})

                fecha_ahora = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                cur.execute('''
                    UPDATE paquetes 
                    SET estado_paquete = 'RECHAZADO', motivo_incidencia = ?, fecha_rechazo = ?
                    WHERE id_paquete = ?
                ''', (motivo, fecha_ahora, pk['id_paquete']))

                cur.execute('''
                    INSERT INTO bitacora_movimientos (id_paquete, estado_anterior, estado_nuevo, id_usuario, motivo)
                    VALUES (?, ?, 'RECHAZADO', ?, ?)
                ''', (pk['id_paquete'], pk['estado_paquete'], id_usuario_reporta, f'Rechazo registrado: {motivo}. Ingresado a bodega para control de inventario.'))
                conn.commit()

                return self._send_json(200, {
                    'ok': True,
                    'mensaje': f'Paquete [{pk["codigo_guia"]}] marcado como RECHAZADO y registrado en bodega',
                    'guia': pk['codigo_guia'],
                    'estado': 'RECHAZADO'
                })

            # 3. Reasignar paquete de bodega para siguiente día / nueva ruta (por el Admin)
            elif path.startswith('/api/paquetes/') and path.endswith('/reasignar'):
                id_pk = path.split('/')[3]
                id_nuevo_rep = body.get('id_repartidor')
                if not id_nuevo_rep:
                    return self._send_json(400, {'ok': False, 'mensaje': 'Debe seleccionar un repartidor para reasignar la ruta'})

                cur.execute('SELECT * FROM paquetes WHERE id_paquete = ? OR codigo_guia = ?', (id_pk, id_pk))
                pk = cur.fetchone()
                if not pk:
                    return self._send_json(404, {'ok': False, 'mensaje': 'Paquete no encontrado en bodega'})

                cur.execute('SELECT (nombre || " " || apellidos) as nombre FROM usuarios WHERE id_usuario = ?', (id_nuevo_rep,))
                rep = cur.fetchone()
                nombre_rep = rep['nombre'] if rep else 'Repartidor'

                cur.execute('''
                    UPDATE paquetes 
                    SET id_repartidor = ?, estado_paquete = 'ASIGNADO', reasignado = (reasignado + 1)
                    WHERE id_paquete = ?
                ''', (id_nuevo_rep, pk['id_paquete']))

                cur.execute('''
                    INSERT INTO bitacora_movimientos (id_paquete, estado_anterior, estado_nuevo, id_usuario, motivo)
                    VALUES (?, ?, 'ASIGNADO', 1, ?)
                ''', (pk['id_paquete'], pk['estado_paquete'], f'Reasignado por el Administrador para segundo intento de entrega a {nombre_rep}'))
                conn.commit()

                return self._send_json(200, {
                    'ok': True,
                    'mensaje': f'Paquete [{pk["codigo_guia"]}] reasignado exitosamente a {nombre_rep} para nueva ruta'
                })

            # 4. Actualización general de estatus (ej: ENTREGADO)
            elif path.startswith('/api/paquetes/') and path.endswith('/estatus'):
                id_pk = path.split('/')[3]
                nuevo_estado = body.get('nuevo_estado')
                motivo = body.get('motivo_incidencia') or ''

                cur.execute('SELECT * FROM paquetes WHERE id_paquete = ? OR codigo_guia = ?', (id_pk, id_pk))
                pk = cur.fetchone()
                if not pk:
                    return self._send_json(404, {'ok': False, 'mensaje': 'Paquete no encontrado'})

                f_entrega = datetime.now().strftime('%Y-%m-%d %H:%M:%S') if nuevo_estado == 'ENTREGADO' else None
                f_rechazo = datetime.now().strftime('%Y-%m-%d %H:%M:%S') if nuevo_estado in ['RECHAZADO', 'NO_ENTREGADO'] else None

                cur.execute('''
                    UPDATE paquetes 
                    SET estado_paquete = ?, 
                        motivo_incidencia = COALESCE(?, motivo_incidencia),
                        fecha_entrega = COALESCE(?, fecha_entrega),
                        fecha_rechazo = COALESCE(?, fecha_rechazo)
                    WHERE id_paquete = ?
                ''', (nuevo_estado, motivo if motivo else None, f_entrega, f_rechazo, pk['id_paquete']))

                desc_motivo = f"Cambio de estado a {nuevo_estado}"
                if motivo:
                    desc_motivo += f": {motivo}"

                cur.execute('''
                    INSERT INTO bitacora_movimientos (id_paquete, estado_anterior, estado_nuevo, id_usuario, motivo)
                    VALUES (?, ?, ?, 1, ?)
                ''', (pk['id_paquete'], pk['estado_paquete'], nuevo_estado, desc_motivo))
                conn.commit()

                return self._send_json(200, {'ok': True, 'mensaje': f'Estatus actualizado a [{nuevo_estado}]'})

            else:
                return self._send_json(404, {'ok': False, 'mensaje': 'Ruta PATCH no encontrada'})

        except Exception as e:
            return self._send_json(500, {'ok': False, 'mensaje': str(e)})
        finally:
            conn.close()

def run():
    init_database()
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer(("", PORT), RequestHandler) as httpd:
        print("=================================================================")
        print(f"[START] SISTEMA WEB DE GESTION LOGISTICA MERCADO LIBRE - TESI")
        print(f"[WEB] Servidor Web & API corriendo en: http://localhost:{PORT}")
        print(f"[DB]  Base de datos activa: SQLite ('logistica.db')")
        print(f"[AUTH] Admin predeterminado: admin@bdo.com.mx | Pass: Admin1234#")
        print(f"[AGENCIAS] Biker | Juquila | BDO - Control de Rechazos & Reasignacion")
        print("=================================================================")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor detenido por el usuario.")
            httpd.server_close()

if __name__ == '__main__':
    run()
