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

Configuración por variables de entorno: LOGISTICA_DB, PORT, HOST, ADMIN_PASSWORD.
Datos de demostración: python server.py --demo (solo con la tabla usuarios vacía).
=============================================================================
"""

import http.server
import json
import sqlite3
import os
import re
import sys
import math
import time
import hmac
import hashlib
import secrets
import threading
import traceback
import urllib.parse
from datetime import datetime, date, timedelta

# Asegurar codificación UTF-8 en consola de Windows
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get('PORT') or 5000)
HOST = os.environ.get('HOST', '')
DB_FILE = os.environ.get('LOGISTICA_DB') or os.path.join(BASE_DIR, 'logistica.db')
FRONTEND_DIR = os.path.join(BASE_DIR, 'frontend')

http.server.ThreadingHTTPServer.request_queue_size = 128  # el valor por omisión (5) rechaza ráfagas de conexiones simultáneas
AGENCIAS = ['Biker', 'Juquila', 'BDO']
MAX_BODY = 1024 * 1024
SESION_SEGUNDOS = 8 * 3600
MIN_PASSWORD = 8
MAX_PASSWORD = 200
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2 ** 14, 8, 1

# ---------------------------------------------------------------------------
# Contraseñas
# ---------------------------------------------------------------------------

def hash_password(pwd: str) -> str:
    """scrypt con sal aleatoria por usuario; formato autodescriptivo scrypt$n$r$p$sal$hash"""
    salt = os.urandom(16)
    h = hashlib.scrypt(pwd.encode('utf-8'), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=32)
    return f'scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${h.hex()}'

def verify_password(pwd: str, almacenado: str):
    """Devuelve (coincide, es_legado). Acepta SHA-256 hexadecimal sin sal (legado)."""
    try:
        if almacenado.startswith('scrypt$'):
            _, n, r, p, salt, h = almacenado.split('$')
            calc = hashlib.scrypt(pwd.encode('utf-8'), salt=bytes.fromhex(salt),
                                  n=int(n), r=int(r), p=int(p), dklen=len(h) // 2)
            return hmac.compare_digest(calc.hex(), h), False
        return hmac.compare_digest(hashlib.sha256(pwd.encode('utf-8')).hexdigest(), almacenado), True
    except Exception:
        return False, False

DUMMY_HASH = hash_password('contraseña-inexistente')

# ---------------------------------------------------------------------------
# Base de datos
# ---------------------------------------------------------------------------

def get_conn():
    """Única vía de conexión: claves foráneas activas, espera por bloqueo y filas tipo dict"""
    conn = sqlite3.connect(DB_FILE, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    conn.execute('PRAGMA busy_timeout=10000')
    return conn

def init_database(demo=False):
    """Crea/migra el esquema. Nunca reescribe datos existentes."""
    conn = get_conn()
    try:
        _init_database(conn, demo)
    finally:
        conn.close()  # si algo falla, el cierre revierte la migración completa
    print(f"[OK] [SQLITE] Base de datos '{DB_FILE}' lista.")

def _init_database(conn, demo):
    cur = conn.cursor()
    cur.execute('BEGIN IMMEDIATE')  # migración atómica: un corte a mitad no deja columnas sin su relleno (doble pago)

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
        debe_cambiar_password INTEGER NOT NULL DEFAULT 0,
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
        id_corte INTEGER,
        FOREIGN KEY (id_repartidor) REFERENCES usuarios (id_usuario),
        FOREIGN KEY (id_corte) REFERENCES cortes_caja (id_corte)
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
        id_repartidor INTEGER,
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

    # 7. Sesiones (se guarda solo el SHA-256 del token)
    cur.execute('''
    CREATE TABLE IF NOT EXISTS sesiones (
        token_hash TEXT PRIMARY KEY,
        id_usuario INTEGER NOT NULL,
        expira REAL NOT NULL,
        FOREIGN KEY (id_usuario) REFERENCES usuarios (id_usuario)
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
    if 'id_corte' not in cols_p:
        cur.execute("ALTER TABLE paquetes ADD COLUMN id_corte INTEGER REFERENCES cortes_caja (id_corte)")
        # lo ya liquidado en la fase anterior (un corte por día de entrega) no debe pagarse de nuevo
        cur.execute('''UPDATE paquetes SET id_corte = (SELECT c.id_corte FROM cortes_caja c
                       WHERE c.id_repartidor = paquetes.id_repartidor AND c.fecha_corte = date(paquetes.fecha_entrega)
                         AND c.estado_pago = 'PAGADO')
                       WHERE estado_paquete = 'ENTREGADO' AND fecha_entrega IS NOT NULL''')

    cur.execute('PRAGMA table_info(bitacora_movimientos)')
    if 'id_repartidor' not in [c[1] for c in cur.fetchall()]:
        cur.execute("ALTER TABLE bitacora_movimientos ADD COLUMN id_repartidor INTEGER")
        # mejor esfuerzo: el repartidor actual del paquete (el historial previo no guardaba quién lo tenía)
        cur.execute('''UPDATE bitacora_movimientos SET id_repartidor =
                       (SELECT p.id_repartidor FROM paquetes p WHERE p.id_paquete = bitacora_movimientos.id_paquete)
                       WHERE estado_nuevo != 'EN_BODEGA' ''')

    cur.execute('PRAGMA table_info(usuarios)')
    cols_u = [c[1] for c in cur.fetchall()]
    if 'agencia_asignada' not in cols_u:
        cur.execute("ALTER TABLE usuarios ADD COLUMN agencia_asignada TEXT DEFAULT 'BDO'")
    if 'debe_cambiar_password' not in cols_u:
        cur.execute("ALTER TABLE usuarios ADD COLUMN debe_cambiar_password INTEGER NOT NULL DEFAULT 0")
        # Los hashes legados (SHA-256 sin sal) corresponden a una contraseña publicada en el README
        cur.execute("UPDATE usuarios SET debe_cambiar_password = 1 WHERE password_hash NOT LIKE 'scrypt$%'")

    for ix in ('paquetes (id_repartidor, estado_paquete)', 'paquetes (estado_paquete)', 'paquetes (id_corte)',
               'bitacora_movimientos (id_paquete)', 'bitacora_movimientos (id_repartidor, estado_nuevo)',
               'cortes_caja (fecha_corte)', 'sesiones (id_usuario)'):
        cur.execute(f"CREATE INDEX IF NOT EXISTS ix_{ix.split(' ')[0]}_{ix.split('(')[1].rstrip(')').replace(', ', '_')} ON {ix}")

    # Roles: siempre INSERT OR IGNORE
    for r in [(1, 'ADMINISTRADOR', 'Control general, cortes y administración'),
              (2, 'OPERADOR', 'Recepción en bodega y despacho'),
              (3, 'REPARTIDOR', 'Ruta de entrega última milla')]:
        cur.execute('INSERT OR IGNORE INTO roles (id_rol, nombre_rol, descripcion) VALUES (?, ?, ?)', r)

    # Semilla solo con usuarios vacío
    cur.execute('SELECT COUNT(*) FROM usuarios')
    if cur.fetchone()[0] == 0:
        if demo:
            _sembrar_demo(cur)
            print("[DEMO] Datos de demostración cargados (contraseña de los usuarios demo: Admin1234#).")
        else:
            pwd = os.environ.get('ADMIN_PASSWORD')
            generada = not pwd
            if generada:
                pwd = secrets.token_urlsafe(12)
            elif len(pwd) < MIN_PASSWORD:
                raise SystemExit(f'ADMIN_PASSWORD debe tener al menos {MIN_PASSWORD} caracteres')
            cur.execute('''
            INSERT INTO usuarios (matricula_empleado, nombre, apellidos, email, password_hash, telefono, id_rol, tarifa_paquete, agencia_asignada, activo, debe_cambiar_password)
            VALUES ('ADM-001', 'David Eduardo', 'Gil Matias', 'admin@bdo.com.mx', ?, '5512345678', 1, 0.00, 'BDO', 1, 1)
            ''', (hash_password(pwd),))
            if generada:
                print(f"[AUTH] Administrador inicial creado: admin@bdo.com.mx | Contraseña temporal (se muestra UNA sola vez): {pwd}")
            else:
                print("[AUTH] Administrador inicial creado: admin@bdo.com.mx con la contraseña de ADMIN_PASSWORD")
            print("[AUTH] Se exigirá cambiar la contraseña en el primer inicio de sesión.")

    conn.commit()

def _sembrar_demo(cur):
    pwd = hash_password("Admin1234#")
    usuarios = [
        (1, 'ADM-001', 'David Eduardo', 'Gil Matias', 'admin@bdo.com.mx', '5512345678', 1, 0.00, 'BDO'),
        (2, 'OPE-001', 'Carlos', 'Mendoza Ramos', 'operador@bdo.com.mx', '5523456789', 2, 0.00, 'BDO'),
        (3, 'REP-001', 'Alejandro', 'Torres López', 'repartidor1@bdo.com.mx', '5534567890', 3, 20.00, 'Juquila'),
        (4, 'REP-002', 'Jorge Luis', 'Pérez Morales', 'repartidor2@bdo.com.mx', '5545678901', 3, 18.00, 'Biker'),
        (5, 'REP-003', 'Manuel', 'Reyes Flores', 'repartidor3@bdo.com.mx', '5556789012', 3, 18.00, 'BDO'),
    ]
    for u in usuarios:
        cur.execute('''
        INSERT INTO usuarios (id_usuario, matricula_empleado, nombre, apellidos, email, password_hash, telefono, id_rol, tarifa_paquete, agencia_asignada, activo, debe_cambiar_password)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 0)
        ''', u[:5] + (pwd,) + u[5:])

    hoy_dt = date.today()
    hoy = hoy_dt.isoformat()
    ayer = (hoy_dt - timedelta(days=1)).isoformat()
    # Asistencia semilla
    cur.execute('INSERT OR IGNORE INTO asistencia (id_usuario, fecha, hora_entrada, estado, observaciones) VALUES (3, ?, "07:50:00", "PRESENTE", "Puntual en patio de carga")', (hoy,))
    cur.execute('INSERT OR IGNORE INTO asistencia (id_usuario, fecha, hora_entrada, estado, observaciones) VALUES (4, ?, "08:15:00", "RETARDO", "Tráfico en autopista Méx-Puebla")', (hoy,))
    cur.execute('INSERT OR IGNORE INTO asistencia (id_usuario, fecha, hora_entrada, estado, observaciones) VALUES (5, ?, "07:45:00", "PRESENTE", "Asignado a zona Zoquiapan")', (hoy,))

    # Paquetes semilla con Agencias (Biker, Juquila, BDO) y datos reales de la foto
    paquetes_semilla = [
        ('47785072515', 'Mercado Libre Fulfillment FCD02', 'Diego Andrés (ANDRESDIEGO20220824122348)', 'Calle Lirios 5, Col. Jardines de San Marcos, Chalco', '56643', 'Chalco / Jardines de San Marcos', 3, 'EN_RUTA', 'Reasignado tras primer intento en día anterior', 'Juquila', '#DC211_64', 'SMX2', ayer + ' 07:30:00', None, None, 1),
        ('ML-MX-9823019283-A', 'Fulfillment Tepotzotlán SMX2', 'Roberto Sánchez Cruz', 'Av. Cuauhtémoc Mz 14 Lt 5, Col. Centro', '56530', 'Ixtapaluca Centro', 3, 'ENTREGADO', None, 'Juquila', '#DC211_65', 'SMX2', hoy + ' 08:30:00', hoy + ' 13:45:00', None, 0),
        ('ML-MX-4729103847-B', 'Fulfillment Tepotzotlán SMX2', 'María del Carmen Luna', 'Calle Zaragoza #45, Bo. San Pedro', '56530', 'Ixtapaluca Centro', 3, 'ENTREGADO', None, 'BDO', '#DC212_10', 'SMX2', hoy + ' 08:30:00', hoy + ' 14:10:00', None, 0),
        ('ML-MX-6372819024-C', 'Mercado Libre Oficial', 'Fernando Aguilar Bravo', 'Calle Hidalgo Mz 2 Lt 8, Col. San Francisco', '56530', 'Ixtapaluca Centro', 3, 'RECHAZADO', 'Cliente no reconoció la compra y rechazó recibir el producto', 'Juquila', '#DC211_80', 'SMX2', hoy + ' 08:30:00', None, hoy + ' 12:20:00', 0),
        ('ML-BIK-1928374650-D', 'Xiaomi Store ML', 'Gerardo Hinojosa Peñaloza', 'Circuito San Jerónimo #12, Los Héroes', '56560', 'Ayotla', 4, 'EN_RUTA', None, 'Biker', '#BK-091_22', 'SMX2', hoy + ' 09:00:00', None, None, 0),
        ('ML-BIK-7788990011-G', 'Samsung Oficial ML', 'Eduardo Bautista Morales', 'Calle Morelos #88, Col. Tlalpizahuac', '56570', 'Tlalpizahuac', 4, 'ENTREGADO', None, 'Biker', '#BK-091_23', 'SMX2', hoy + ' 09:15:00', hoy + ' 14:30:00', None, 0),
        ('ML-MX-5511223344-F', 'Samsung Store ML', 'Karla Beatriz Morales', 'Av. San Buenaventura #102', '56535', 'San Buenaventura', 3, 'RECHAZADO', 'Domicilio cerrado - No contestaron teléfono de contacto (1er intento)', 'BDO', '#DC213_04', 'SMX2', hoy + ' 07:00:00', None, hoy + ' 13:10:00', 0),
        ('ML-JUQ-8273649102-E', 'Fulfillment Tepotzotlán SMX2', 'Patricia Velázquez', 'Carr. Federal Méx-Pue km 31, Zoquiapan', '56530', 'Zoquiapan', None, 'EN_BODEGA', None, 'Juquila', '#JUQ-110_01', 'SMX2', hoy + ' 07:15:00', None, None, 0),
        ('ML-BIK-3344556677-H', 'Apple Reseller ML', 'Alejandra Jiménez Ruiz', 'Av. Acozac #30, Los Álamos', '56530', 'Ixtapaluca', None, 'EN_BODEGA', None, 'Biker', '#BK-092_01', 'SMX2', hoy + ' 07:20:00', None, None, 0),
        ('ML-BDO-9900112233-I', 'Mercado Envíos Extra', 'Mauricio Cordero', 'Calle Palma #14, San Marcos Huixtoco', '56640', 'Chalco', None, 'EN_BODEGA', None, 'BDO', '#BDO-201_01', 'SMX2', hoy + ' 07:25:00', None, None, 0),
    ]
    for p in paquetes_semilla:
        cur.execute('''
        INSERT INTO paquetes (
            codigo_guia, remitente, destinatario, direccion_entrega, codigo_postal, zona,
            id_repartidor, estado_paquete, motivo_incidencia, agencia, etiqueta_ruta,
            hub_estacion, fecha_ingreso, fecha_entrega, fecha_rechazo, reasignado
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', p)
        # bitácora coherente con el estado sembrado
        pid, rep_, est, ing = cur.lastrowid, p[6], p[7], p[12]
        movs = [(None, 'EN_BODEGA', None, ing, None)]
        if rep_:
            movs += [('EN_BODEGA', 'ASIGNADO', rep_, ing, None), ('ASIGNADO', 'EN_RUTA', rep_, ing, None)]
            if est == 'ENTREGADO':
                movs.append(('EN_RUTA', 'ENTREGADO', rep_, p[13], None))
            elif est == 'RECHAZADO':
                movs.append(('EN_RUTA', 'RECHAZADO', rep_, p[14], p[8]))
        for ant, nuevo, r_, f, mot in movs:
            cur.execute('''INSERT INTO bitacora_movimientos (id_paquete, estado_anterior, estado_nuevo, id_usuario, motivo, fecha_movimiento, id_repartidor)
                           VALUES (?, ?, ?, 2, ?, ?, ?)''', (pid, ant, nuevo, mot or 'Datos de demostración', f, r_))

# ---------------------------------------------------------------------------
# Autorización (deny by default) y utilidades de validación
# ---------------------------------------------------------------------------

ADMIN, OPERADOR, REPARTIDOR = 1, 2, 3
A, AO, TODOS, AR = {ADMIN}, {ADMIN, OPERADOR}, {ADMIN, OPERADOR, REPARTIDOR}, {ADMIN, REPARTIDOR}

PUBLICAS = {('GET', '/api/health'), ('POST', '/api/auth/login')}
EXENTAS_CAMBIO = {('GET', '/api/auth/perfil'), ('POST', '/api/auth/logout'), ('POST', '/api/auth/cambiar-password')}
ID = r'[^/]+'
RUTAS = [(m, re.compile(p), roles) for m, p, roles in [
    ('GET', '/api/auth/perfil', TODOS), ('POST', '/api/auth/logout', TODOS),
    ('POST', '/api/auth/cambiar-password', TODOS),
    ('POST', '/api/usuarios', A), ('GET', '/api/usuarios', A),
    ('GET', '/api/cortes', A), ('POST', '/api/cortes', A), ('GET', '/api/dashboard/metricas', A),
    ('GET', '/api/cortes/calcular-preliminar', AR),
    ('GET', '/api/cortes/pendientes', A), ('POST', '/api/cortes/liquidar-todo', A),
    ('GET', '/api/nomina/semanal', AR),
    ('PUT', r'/api/usuarios/[0-9]{1,10}', A), ('PATCH', r'/api/usuarios/[0-9]{1,10}/estado', A),
    ('POST', r'/api/usuarios/[0-9]{1,10}/restablecer-password', A),
    ('POST', '/api/paquetes', AO), ('POST', '/api/paquetes/lote', AO),
    ('PATCH', f'/api/paquetes/{ID}/asignar', AO), ('PATCH', f'/api/paquetes/{ID}/reasignar', AO),
    ('GET', '/api/asistencia', AO), ('POST', '/api/asistencia', AO),
    ('GET', '/api/bodega/rechazados', AO), ('GET', '/api/agencias/resumen', AO),
    ('GET', '/api/usuarios/repartidores-activos', AO),
    ('GET', '/api/paquetes', TODOS), ('GET', f'/api/paquetes/{ID}/historial', TODOS),
    ('PATCH', f'/api/paquetes/{ID}/estatus', AO), ('PATCH', f'/api/paquetes/{ID}/rechazar', AO),
]]

def roles_permitidos(metodo, path):
    for m, rx, roles in RUTAS:
        if m == metodo and rx.fullmatch(path):
            return roles
    return None

class ApiError(Exception):
    def __init__(self, status, mensaje, **extra):
        self.status, self.payload = status, {'ok': False, 'mensaje': mensaje, **extra}

def _s(body, key, default=''):
    v = body.get(key)
    if v is None:
        return default
    if not isinstance(v, str):
        raise ApiError(400, f'El campo {key} debe ser texto')
    if len(v) > MAX_TXT:
        raise ApiError(400, f'El campo {key} excede {MAX_TXT} caracteres')
    return v.strip()

def _i(v, nombre, default=None):
    if v is None or v == '':
        if default is None:
            raise ApiError(400, f'{nombre} es obligatorio')
        return default
    try:
        if isinstance(v, float) and not v.is_integer():
            raise ValueError
        n = int(v)
    except (TypeError, ValueError, OverflowError):
        raise ApiError(400, f'{nombre} inválido')
    if isinstance(v, bool) or abs(n) > 2 ** 31:
        raise ApiError(400, f'{nombre} inválido')
    return n

def _f(v, nombre, default):
    if v is None or v == '':
        return default
    if isinstance(v, bool):
        raise ApiError(400, f'{nombre} inválido')
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise ApiError(400, f'{nombre} inválido')
    if not math.isfinite(x):
        raise ApiError(400, f'{nombre} inválido')
    return x

RX_FECHA = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
RX_HORA = re.compile(r'([01][0-9]|2[0-3]):[0-5][0-9](:[0-5][0-9])?')
RX_GUIA = re.compile(r'[A-Z0-9][A-Z0-9._-]{0,63}')  # solo códigos que caben en una URL sin codificar
MAX_TXT = 500
ESTADOS = ['EN_BODEGA', 'ASIGNADO', 'EN_RUTA', 'ENTREGADO', 'RECHAZADO', 'NO_ENTREGADO', 'DEVUELTO']
ESTADOS_ASISTENCIA = ['PRESENTE', 'RETARDO', 'FALTA', 'JUSTIFICANTE']
NECESITA_MOTIVO = {'RECHAZADO', 'NO_ENTREGADO', 'DEVUELTO'}
SOLO_STAFF = {'EN_BODEGA', 'DEVUELTO'}
TRANSICIONES = (
    {('ASIGNADO', 'EN_RUTA'), ('ENTREGADO', 'EN_RUTA')}
    | {(a, b) for a in ('ASIGNADO', 'EN_RUTA') for b in ('ENTREGADO', 'RECHAZADO', 'NO_ENTREGADO')}
    | {(a, 'EN_BODEGA') for a in ('RECHAZADO', 'NO_ENTREGADO')}
    | {(a, 'DEVUELTO') for a in ('EN_BODEGA', 'RECHAZADO', 'NO_ENTREGADO')}
)
DIAS = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']

def hoy():
    return date.today().isoformat()

def _fecha(v, nombre='fecha', futuro=False):
    """Fecha ISO calendario válida (por defecto hoy); rechaza futuras salvo futuro=True"""
    if v is None or v == '':
        return hoy()
    if not isinstance(v, str) or not RX_FECHA.fullmatch(v.strip()):
        raise ApiError(400, f'{nombre} debe tener formato AAAA-MM-DD')
    try:
        d = date.fromisoformat(v.strip())
    except ValueError:
        raise ApiError(400, f'{nombre} no es una fecha válida')
    if not 1970 <= d.year <= 2100:
        raise ApiError(400, f'{nombre} fuera de rango')
    if d > date.today() and not futuro:
        raise ApiError(400, f'{nombre} no puede ser futura')
    return d.isoformat()

def _hora(v, nombre):
    if not RX_HORA.fullmatch(v):
        raise ApiError(400, f'{nombre} debe tener formato HH:MM o HH:MM:SS')
    return v if len(v) == 8 else v + ':00'

def _motivo(body):
    m = _s(body, 'motivo_incidencia')
    if len(m) < 5:
        raise ApiError(400, 'El motivo es obligatorio (mínimo 5 caracteres)')
    return m

def _monto(v, nombre):
    if isinstance(v, bool):
        raise ApiError(400, f'{nombre} inválido')
    x = _f(v, nombre, 0.0)
    if not 0 <= x <= 10 ** 7:
        raise ApiError(400, f'{nombre} debe ser un monto entre 0 y 10000000')
    return round(x, 2)

def _bitacora(cur, id_pk, anterior, nuevo, uid, motivo, id_rep):
    cur.execute('''INSERT INTO bitacora_movimientos (id_paquete, estado_anterior, estado_nuevo, id_usuario, motivo, id_repartidor)
                   VALUES (?, ?, ?, ?, ?, ?)''', (id_pk, anterior, nuevo, uid, motivo, id_rep))

def _stats_dia(cur, id_rep, fecha):
    """Entregas y rechazos de un repartidor en un día (fuente única para cortes, nómina y dashboard)"""
    cur.execute("""SELECT COUNT(*) FROM paquetes WHERE id_repartidor = ? AND estado_paquete = 'ENTREGADO'
                   AND date(fecha_entrega) = ?""", (id_rep, fecha))
    ent = cur.fetchone()[0]
    cur.execute("""SELECT COUNT(DISTINCT b.id_paquete),
                          COUNT(DISTINCT CASE WHEN b.estado_nuevo = 'NO_ENTREGADO' THEN b.id_paquete END),
                          COUNT(DISTINCT CASE WHEN NOT EXISTS (SELECT 1 FROM paquetes p WHERE p.id_paquete = b.id_paquete
                              AND p.estado_paquete = 'ENTREGADO' AND p.id_repartidor = b.id_repartidor
                              AND date(p.fecha_entrega) = ?) THEN b.id_paquete END)
                   FROM bitacora_movimientos b
                   WHERE b.id_repartidor = ? AND b.estado_nuevo IN ('RECHAZADO', 'NO_ENTREGADO')
                     AND date(b.fecha_movimiento) = ?""", (fecha, id_rep, fecha))
    rech, no_ent, rech_excl = cur.fetchone()
    activos = 0
    if fecha == hoy():
        cur.execute("SELECT COUNT(*) FROM paquetes WHERE id_repartidor = ? AND estado_paquete IN ('ASIGNADO', 'EN_RUTA')", (id_rep,))
        activos = cur.fetchone()[0]
    asig = ent + rech_excl + activos
    return {'entregados': ent, 'rechazados': rech, 'no_entregados': no_ent, 'activos': activos,
            'asignados': asig, 'efectividad': round(ent / asig * 100, 1) if asig else 0.0}

def calcular_corte(cur, id_rep, fecha):
    """Cálculo único del corte (lo usan calcular-preliminar y POST /api/cortes)"""
    cur.execute("""SELECT id_usuario, matricula_empleado, (nombre || ' ' || apellidos) AS nombre, tarifa_paquete,
                          agencia_asignada, activo FROM usuarios WHERE id_usuario = ? AND id_rol = 3""", (id_rep,))
    rep = cur.fetchone()
    if not rep:
        raise ApiError(404, 'Repartidor no encontrado')
    cur.execute("""SELECT id_paquete FROM paquetes WHERE id_repartidor = ? AND estado_paquete = 'ENTREGADO'
                   AND id_corte IS NULL AND date(fecha_entrega) <= ?""", (id_rep, fecha))
    ids = [r[0] for r in cur.fetchall()]
    tarifa = float(rep['tarifa_paquete'] or 0)
    return {'repartidor': dict(rep), 'tarifa': tarifa, 'ids': ids, 'subtotal': round(len(ids) * tarifa, 2),
            'dia': _stats_dia(cur, id_rep, fecha)}

def crear_corte(cur, uid, id_rep, fecha, bono, desc, obs):
    cur.execute('SELECT 1 FROM cortes_caja WHERE id_repartidor = ? AND fecha_corte = ?', (id_rep, fecha))
    if cur.fetchone():
        raise ApiError(409, f'Ya existe un corte de este repartidor para {fecha}')
    c = calcular_corte(cur, id_rep, fecha)
    n, sub, d = len(c['ids']), c['subtotal'], c['dia']
    if n == 0:
        raise ApiError(409, 'No hay entregas pendientes de pago para este repartidor')
    if (bono or desc) and not obs:
        raise ApiError(400, 'Las observaciones son obligatorias cuando hay bono o descuento')
    if desc > round(sub + bono, 2):
        raise ApiError(400, 'El descuento no puede superar el subtotal más el bono')
    total = round(sub + bono - desc, 2)
    cur.execute('''INSERT INTO cortes_caja (id_repartidor, fecha_corte, total_asignados, total_entregados, total_rechazados,
                   total_no_entregados, tarifa_aplicada, subtotal_entregas, bono_adicional, descuentos, total_pagar,
                   estado_pago, observaciones, id_administrador) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PAGADO', ?, ?)''',
                (id_rep, fecha, d['asignados'], n, d['rechazados'], d['no_entregados'], c['tarifa'], sub, bono, desc, total, obs, uid))
    id_corte = cur.lastrowid
    cur.executemany('UPDATE paquetes SET id_corte = ? WHERE id_paquete = ?', [(id_corte, i) for i in c['ids']])
    return {'id_corte': id_corte, 'id_repartidor': id_rep, 'fecha_corte': fecha, 'total_entregados': n,
            'tarifa_aplicada': c['tarifa'], 'subtotal_entregas': sub, 'bono_adicional': bono, 'descuentos': desc,
            'total_pagar': total, 'estado_pago': 'PAGADO'}

def _paga_dia(cur, id_rep, d, tarifa):
    """(entregados, paga, liquidado, pagados): lo pagado usa la tarifa de su corte, lo pendiente la vigente"""
    cur.execute("""SELECT p.id_corte, c.tarifa_aplicada FROM paquetes p LEFT JOIN cortes_caja c ON c.id_corte = p.id_corte
                   WHERE p.id_repartidor = ? AND p.estado_paquete = 'ENTREGADO' AND date(p.fecha_entrega) = ?""", (id_rep, d))
    filas = cur.fetchall()
    paga = liq = 0.0
    for f in filas:
        t = f['tarifa_aplicada'] if f['id_corte'] else tarifa
        paga += t
        liq += t if f['id_corte'] else 0
    return len(filas), round(paga, 2), round(liq, 2), sum(1 for f in filas if f['id_corte'])

# shortcut: el límite de intentos fallidos vive en memoria, se reinicia al reiniciar el servidor y no se comparte entre procesos; pasar a tabla SQLite si hace falta.
_fallos = {}
_fallos_lock = threading.Lock()
MAX_FALLOS, VENTANA_FALLOS, MAX_CLAVES = 5, 300, 10000

def _recientes(key, ahora):
    return [t for t in _fallos.get(key, []) if ahora - t < VENTANA_FALLOS]

def bloqueado(key):
    with _fallos_lock:
        return len(_recientes(key, time.time())) >= MAX_FALLOS

def registrar_fallo(key):
    ahora = time.time()
    with _fallos_lock:
        if key not in _fallos and len(_fallos) >= MAX_CLAVES:
            for k in [k for k in _fallos if not _recientes(k, ahora)]:
                del _fallos[k]
            if len(_fallos) >= MAX_CLAVES:
                _fallos.clear()
        _fallos[key] = _recientes(key, ahora) + [ahora]

def limpiar_fallos(key):
    with _fallos_lock:
        _fallos.pop(key, None)

# ---------------------------------------------------------------------------
# Manejador HTTP
# ---------------------------------------------------------------------------

class RequestHandler(http.server.SimpleHTTPRequestHandler):
    """Manejador HTTP que combina servidor de archivos estáticos y API REST"""
    timeout = 30  # un cliente que anuncia un cuerpo y no lo envía no retiene el hilo para siempre

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=FRONTEND_DIR, **kwargs)

    def end_headers(self):
        self.send_header('X-Content-Type-Options', 'nosniff')
        super().end_headers()

    def list_directory(self, path):
        self.send_error(404, 'No encontrado')
        return None

    def _send_json(self, status_code, data):
        self._resp = (status_code, data)  # se envía al terminar la transacción (ver _dispatch)

    def _enviar(self, status_code, data):
        cuerpo = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(cuerpo)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        self._dispatch('GET')

    def do_POST(self):
        self._dispatch('POST')

    def do_PATCH(self):
        self._dispatch('PATCH')

    def do_PUT(self):
        self._dispatch('PUT')

    def _no_permitido(self):
        self._enviar(405, {'ok': False, 'mensaje': 'Método no permitido'})

    do_DELETE = do_OPTIONS = _no_permitido

    def do_HEAD(self):
        self._no_permitido() if self.path.startswith('/api') else super().do_HEAD()

    def _leer_cuerpo(self):
        try:
            n = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            n = -1
        if n < 0:
            self.close_connection = True
            raise ApiError(400, 'Content-Length inválido')
        if n > MAX_BODY:
            restante = min(n, 2 * MAX_BODY)  # vaciar un poco para que el cliente reciba la respuesta
            while restante > 0:
                chunk = self.rfile.read(min(65536, restante))
                if not chunk:
                    break
                restante -= len(chunk)
            self.close_connection = True
            raise ApiError(413, 'Cuerpo de la petición demasiado grande (máximo 1 MB)')
        return self.rfile.read(n) if n else b''

    @staticmethod
    def _json(raw):
        if not raw:
            return {}
        try:
            body = json.loads(raw.decode('utf-8'))
        except (ValueError, UnicodeDecodeError, RecursionError):
            raise ApiError(400, 'JSON malformado')
        if not isinstance(body, dict):
            raise ApiError(400, 'El cuerpo debe ser un objeto JSON')
        return body

    def _autenticar(self, cur):
        auth = self.headers.get('Authorization') or ''
        if not auth.startswith('Bearer '):
            return None
        self.token_hash = hashlib.sha256(auth[7:].strip().encode('utf-8')).hexdigest()
        cur.execute('''
            SELECT u.*, r.nombre_rol
            FROM sesiones s
            JOIN usuarios u ON s.id_usuario = u.id_usuario
            JOIN roles r ON u.id_rol = r.id_rol
            WHERE s.token_hash = ? AND s.expira > ? AND u.activo = 1
        ''', (self.token_hash, time.time()))
        row = cur.fetchone()
        return dict(row) if row else None

    @staticmethod
    def _usuario_json(u):
        return {
            'id_usuario': u['id_usuario'],
            'matricula_empleado': u['matricula_empleado'],
            'nombre_completo': f"{u['nombre']} {u['apellidos']}",
            'email': u['email'],
            'rol': u['nombre_rol'],
            'tarifa_paquete': u['tarifa_paquete'],
            'agencia_asignada': u.get('agencia_asignada', 'BDO'),
            'debe_cambiar_password': bool(u['debe_cambiar_password'])
        }

    def _dispatch(self, metodo):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if not path.startswith('/api/'):
            if '\x00' in urllib.parse.unquote(path):  # translate_path de la librería revienta con NUL
                return self._enviar(404, {'ok': False, 'mensaje': 'Endpoint no encontrado'})
            if metodo == 'GET':
                return super().do_GET()  # frontend estático
            try:
                self._leer_cuerpo()  # vaciar el cuerpo: responder sin leerlo provoca un reinicio de la conexión en el cliente
            except ApiError as e:
                return self._enviar(e.status, e.payload)
            return self._enviar(404, {'ok': False, 'mensaje': 'Endpoint no encontrado'})

        self.query = urllib.parse.parse_qs(parsed.query)
        conn = get_conn()
        conn.isolation_level = None  # transacciones explícitas: una escritura = un BEGIN IMMEDIATE ... COMMIT
        self.conn = conn
        self._resp = (500, {'ok': False, 'mensaje': 'Error interno del servidor'})
        cur = conn.cursor()
        try:
            raw = self._leer_cuerpo() if metodo != 'GET' else b''
            self.user = None
            if (metodo, path) not in PUBLICAS:
                self.user = self._autenticar(cur)
                if not self.user:
                    return self._send_json(401, {'ok': False, 'mensaje': 'Sesión no válida o expirada'})
                if self.user['debe_cambiar_password'] and (metodo, path) not in EXENTAS_CAMBIO:
                    return self._send_json(403, {'ok': False, 'codigo': 'CAMBIAR_PASSWORD',
                                                 'mensaje': 'Debe cambiar su contraseña antes de continuar'})
                roles = roles_permitidos(metodo, path)
                if roles is None:
                    return self._send_json(404, {'ok': False, 'mensaje': 'Ruta API no encontrada'})
                if self.user['id_rol'] not in roles:
                    return self._send_json(403, {'ok': False, 'mensaje': 'No tiene permisos para esta operación'})
            if metodo == 'GET':
                return self._get(path, self.query, cur)
            body = self._json(raw)
            if (metodo, path) == ('POST', '/api/auth/login'):
                return self._login(body, cur)  # scrypt fuera del bloqueo de escritura
            cur.execute('BEGIN IMMEDIATE')
            {'POST': self._post, 'PATCH': self._patch, 'PUT': self._put}[metodo](path, body, cur)
            cur.execute('COMMIT')
        except ApiError as e:
            self._resp = (e.status, e.payload)
        except TimeoutError:  # cuerpo incompleto: el cliente se quedó callado
            self.close_connection = True
            self._resp = (408, {'ok': False, 'mensaje': 'Tiempo de espera agotado'})
        except Exception:
            traceback.print_exc(file=sys.stderr)
            self._resp = (500, {'ok': False, 'mensaje': 'Error interno del servidor'})
        finally:
            if conn.in_transaction:
                conn.execute('ROLLBACK')
            conn.close()
            self._enviar(*self._resp)

    def _es_repartidor(self):
        return self.user['id_rol'] == REPARTIDOR

    def _paquete(self, cur, id_pk):
        """Busca paquete por id o guía; un repartidor solo ve los suyos (ajeno = no encontrado)"""
        id_pk = urllib.parse.unquote(id_pk)
        pk = None
        # un segmento solo-dígitos es id_paquete si existe; si no (o con ?por=guia) se busca como guía exacta
        if re.fullmatch(r'[1-9][0-9]{0,17}', id_pk) and self.query.get('por') != ['guia']:
            cur.execute('SELECT * FROM paquetes WHERE id_paquete = ?', (int(id_pk),))
            pk = cur.fetchone()
        for g in () if pk else (id_pk, id_pk.upper()):
            cur.execute('SELECT * FROM paquetes WHERE codigo_guia = ?', (g,))
            pk = cur.fetchone()
            if pk:
                break
        if not pk or (self._es_repartidor() and pk['id_repartidor'] != self.user['id_usuario']):
            raise ApiError(404, 'Paquete no encontrado')
        return pk

    @staticmethod
    def _repartidor_activo(cur, id_rep):
        cur.execute('SELECT (nombre || " " || apellidos) as nombre FROM usuarios WHERE id_usuario = ? AND id_rol = 3 AND activo = 1', (id_rep,))
        rep = cur.fetchone()
        if not rep:
            raise ApiError(400, 'Repartidor no válido o inactivo')
        return rep['nombre']

    @classmethod
    def _asignable(cls, cur, id_rep):
        """Repartidor activo con asistencia de hoy PRESENTE o RETARDO"""
        nombre = cls._repartidor_activo(cur, id_rep)
        cur.execute("SELECT 1 FROM asistencia WHERE id_usuario = ? AND fecha = ? AND estado IN ('PRESENTE', 'RETARDO')", (id_rep, hoy()))
        if not cur.fetchone():
            raise ApiError(422, f'{nombre} no tiene asistencia de hoy (PRESENTE o RETARDO)')
        return nombre

    # ------------------------------------------------------------------ GET
    def _get(self, path, query, cur):
        if path == '/api/health':
            return self._send_json(200, {
                'ok': True,
                'sistema': 'Sistema Web de Gestión Logística de Paquetes Mercado Libre y Control Operativo de Repartidores',
                'institucion': 'TESI - Tecnológico de Estudios Superiores de Ixtapaluca',
                'residente': 'David Eduardo Gil Matias',
                'agencias_soportadas': AGENCIAS,
                'status': 'OPERACIONAL',
                'timestamp': datetime.now().isoformat()
            })

        elif path == '/api/auth/perfil':
            return self._send_json(200, {'ok': True, 'usuario': self._usuario_json(self.user)})

        elif path == '/api/dashboard/metricas':
            hoy_ = hoy()
            # Métricas globales de paquetes
            cur.execute('''
                SELECT
                    COUNT(*) as total_paquetes,
                    SUM(CASE WHEN estado_paquete = 'EN_BODEGA' THEN 1 ELSE 0 END) as en_bodega,
                    SUM(CASE WHEN estado_paquete = 'ASIGNADO' THEN 1 ELSE 0 END) as asignados,
                    SUM(CASE WHEN estado_paquete = 'EN_RUTA' THEN 1 ELSE 0 END) as en_ruta,
                    SUM(CASE WHEN estado_paquete = 'ENTREGADO' THEN 1 ELSE 0 END) as entregados,
                    SUM(CASE WHEN estado_paquete = 'RECHAZADO' THEN 1 ELSE 0 END) as rechazados,
                    SUM(CASE WHEN estado_paquete = 'NO_ENTREGADO' THEN 1 ELSE 0 END) as no_entregados,
                    SUM(CASE WHEN estado_paquete = 'DEVUELTO' THEN 1 ELSE 0 END) as devueltos
                FROM paquetes
            ''')
            pk_row = dict(cur.fetchone())
            entregados = pk_row['entregados'] or 0
            rechazados = pk_row['rechazados'] or 0
            efectividad = round((entregados / (entregados + rechazados) * 100), 1) if (entregados + rechazados) > 0 else 0.0
            pk_row['efectividad_porcentaje'] = efectividad

            # Desglose por Agencia (Biker, Juquila, BDO)
            agencias_resumen = {}
            for ag in AGENCIAS:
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
                ent_ag = r['entregados'] or 0
                rech_ag = r['rechazados'] or 0
                r['efectividad'] = round((ent_ag / (ent_ag + rech_ag) * 100), 1) if (ent_ag + rech_ag) > 0 else 0.0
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
            ''', (hoy_,))
            asist_row = dict(cur.fetchone())

            # Rendimiento de HOY por repartidor (entregas reales de hoy)
            cur.execute('''
                SELECT u.id_usuario, (u.nombre || ' ' || u.apellidos) as repartidor, u.matricula_empleado,
                       u.tarifa_paquete, u.agencia_asignada, COALESCE(a.estado, 'SIN_REGISTRO') as estado_asistencia
                FROM usuarios u
                LEFT JOIN asistencia a ON u.id_usuario = a.id_usuario AND a.fecha = ?
                WHERE u.id_rol = 3 AND u.activo = 1
            ''', (hoy_,))
            rendimiento = []
            for r in cur.fetchall():
                item = dict(r)
                st = _stats_dia(cur, item['id_usuario'], hoy_)
                item.update(total_asignados=st['asignados'], entregados=st['entregados'], rechazados=st['rechazados'],
                            en_ruta=st['activos'], efectividad_porcentaje=st['efectividad'],
                            cobro_estimado_hoy=round(st['entregados'] * float(item['tarifa_paquete'] or 0), 2))
                rendimiento.append(item)
            rendimiento.sort(key=lambda x: -x['total_asignados'])

            # Últimos 6 meses calendario (incluye el actual)
            y, m = date.today().year, date.today().month
            meses = []
            for _ in range(6):
                meses.append(f'{y:04d}-{m:02d}')
                y, m = (y, m - 1) if m > 1 else (y - 1, 12)
            mensual = []
            for mes in reversed(meses):
                cur.execute("SELECT COUNT(*) FROM paquetes WHERE estado_paquete = 'ENTREGADO' AND strftime('%Y-%m', fecha_entrega) = ?", (mes,))
                ent = cur.fetchone()[0]
                cur.execute("SELECT COALESCE(SUM(total_pagar), 0) FROM cortes_caja WHERE strftime('%Y-%m', fecha_corte) = ?", (mes,))
                mensual.append({'mes': mes, 'entregados': ent, 'comisiones': round(cur.fetchone()[0], 2)})

            cur.execute('''SELECT COALESCE(SUM(u.tarifa_paquete), 0) FROM paquetes p JOIN usuarios u ON u.id_usuario = p.id_repartidor
                           WHERE p.estado_paquete = 'ENTREGADO' AND p.id_corte IS NULL''')
            pendiente = round(cur.fetchone()[0], 2)
            cur.execute('SELECT COALESCE(AVG(tarifa_paquete), 0) FROM usuarios WHERE id_rol = 3 AND activo = 1')
            finanzas = {'nomina_liquidada_mes': mensual[-1]['comisiones'], 'pendiente_total': pendiente,
                        'tarifa_promedio': round(cur.fetchone()[0], 2)}

            return self._send_json(200, {
                'ok': True,
                'fecha': hoy_,
                'paquetes': pk_row,
                'agencias': agencias_resumen,
                'asistencia': asist_row,
                'rendimiento': rendimiento,
                'mensual': mensual,
                'finanzas': finanzas
            })

        elif path == '/api/agencias/resumen':
            resumen = {}
            for ag in AGENCIAS:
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
                resumen[ag] = dict(cur.fetchone())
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
            for p in paquetes_bodega:
                p.pop('id_corte', None)  # dato de nómina: solo ADMIN (aquí también entra OPERADOR)
            return self._send_json(200, {'ok': True, 'total': len(paquetes_bodega), 'paquetes': paquetes_bodega})

        elif path == '/api/paquetes':
            filtro_estado = query.get('estado', [None])[0]
            filtro_agencia = query.get('agencia', [None])[0]
            filtro_repartidor = query.get('id_repartidor', [None])[0]
            busqueda = query.get('busqueda', [None])[0]
            if busqueda and len(busqueda) > 100:
                raise ApiError(400, 'busqueda excede 100 caracteres')
            if self._es_repartidor():
                filtro_repartidor = self.user['id_usuario']  # el servidor fuerza el filtro

            sql = '''
                SELECT p.*, (u.nombre || ' ' || u.apellidos) as nombre_repartidor, u.matricula_empleado
                FROM paquetes p
                LEFT JOIN usuarios u ON p.id_repartidor = u.id_usuario
                WHERE 1=1
            '''
            params = []
            if filtro_estado and filtro_estado != 'TODOS':
                if filtro_estado not in ESTADOS:
                    raise ApiError(400, 'Estado no válido')
                sql += ' AND p.estado_paquete = ?'
                params.append(filtro_estado)
            if filtro_agencia and filtro_agencia != 'TODAS':
                sql += ' AND UPPER(p.agencia) = UPPER(?)'
                params.append(filtro_agencia)
            if filtro_repartidor:
                sql += ' AND p.id_repartidor = ?'
                params.append(_i(filtro_repartidor, 'id_repartidor'))
            if busqueda:
                sql += ' AND (p.codigo_guia LIKE ? OR p.destinatario LIKE ? OR p.zona LIKE ? OR p.agencia LIKE ?)'
                term = f'%{busqueda}%'
                params.extend([term, term, term, term])

            sql += ' ORDER BY p.id_paquete DESC'
            cur.execute(sql, params)
            paquetes = [dict(r) for r in cur.fetchall()]
            if self.user['id_rol'] != ADMIN:
                for p in paquetes:
                    p.pop('id_corte', None)  # dato de nómina
            return self._send_json(200, {'ok': True, 'total': len(paquetes), 'paquetes': paquetes})

        elif path.startswith('/api/paquetes/') and path.endswith('/historial'):
            p_dict = dict(self._paquete(cur, path.split('/')[3]))
            p_dict.pop('id_corte', None)  # sin datos de nómina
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
            hoy_ = hoy()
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
            ''', (hoy_,))
            repartidores = [dict(r) for r in cur.fetchall()]
            if self.user['id_rol'] == OPERADOR:
                for r in repartidores:
                    del r['tarifa_paquete']
            return self._send_json(200, {'ok': True, 'fecha': hoy_, 'repartidores': repartidores})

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
            fecha = _fecha(query.get('fecha', [None])[0], futuro=True)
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
            fecha = _fecha(query.get('fecha', [None])[0], 'fecha')
            if self._es_repartidor():
                id_rep = self.user['id_usuario']  # forzado: solo el propio
            else:
                id_rep = _i(query.get('id_repartidor', [None])[0], 'id_repartidor')
            c = calcular_corte(cur, id_rep, fecha)
            cur.execute('SELECT * FROM cortes_caja WHERE id_repartidor = ? AND fecha_corte = ?', (id_rep, fecha))
            existente = cur.fetchone()
            d = c['dia']
            return self._send_json(200, {
                'ok': True, 'repartidor': c['repartidor'], 'fecha_corte': fecha, 'tarifa': c['tarifa'],
                'entregas_pendientes': len(c['ids']), 'subtotal_entregas': c['subtotal'],
                'metricas': {'asignados': d['asignados'], 'entregados': d['entregados'], 'rechazados': d['rechazados'],
                             'no_entregados': d['no_entregados'], 'en_ruta': d['activos'], 'efectividad': d['efectividad']},
                'corte_existente': dict(existente) if existente else None})

        elif path == '/api/cortes/pendientes':
            fecha = _fecha(query.get('fecha', [None])[0], 'fecha')
            cur.execute('SELECT id_usuario FROM usuarios WHERE id_rol = 3 ORDER BY nombre, id_usuario')
            lista = []
            for (id_rep,) in cur.fetchall():
                c = calcular_corte(cur, id_rep, fecha)
                r, d = c['repartidor'], c['dia']
                if not r['activo'] and not c['ids']:
                    continue
                cur.execute('SELECT total_pagar FROM cortes_caja WHERE id_repartidor = ? AND fecha_corte = ?', (id_rep, fecha))
                pagado = cur.fetchone()
                lista.append({'id_usuario': id_rep, 'matricula_empleado': r['matricula_empleado'], 'nombre': r['nombre'],
                              'agencia_asignada': r['agencia_asignada'], 'activo': bool(r['activo']), 'tarifa': c['tarifa'],
                              'entregados_hoy': d['entregados'], 'asignados_hoy': d['asignados'],
                              'rechazados_hoy': d['rechazados'], 'efectividad': d['efectividad'],
                              'entregas_pendientes': len(c['ids']), 'total_pendiente': c['subtotal'],
                              'pagado_en_fecha': pagado['total_pagar'] if pagado else None})
            return self._send_json(200, {'ok': True, 'fecha': fecha, 'repartidores': lista})

        elif path == '/api/nomina/semanal':
            d0 = date.fromisoformat(_fecha(query.get('fecha', [None])[0], 'fecha', futuro=True))
            id_rep = self.user['id_usuario'] if self._es_repartidor() else _i(query.get('id_repartidor', [None])[0], 'id_repartidor')
            cur.execute("""SELECT (nombre || ' ' || apellidos) AS nombre, tarifa_paquete FROM usuarios
                           WHERE id_usuario = ? AND id_rol = 3""", (id_rep,))
            rep = cur.fetchone()
            if not rep:
                raise ApiError(404, 'Repartidor no encontrado')
            tarifa = float(rep['tarifa_paquete'] or 0)
            lunes = d0 - timedelta(days=d0.weekday())
            hoy_ = hoy()
            dias, tot = [], dict(asignados=0, entregados=0, rechazados=0, paga=0.0, liquidado=0.0)
            for k in range(7):
                f = (lunes + timedelta(days=k)).isoformat()
                if f > hoy_:
                    if k < 6:
                        dias.append({'dia': DIAS[k], 'fecha': f, 'asignados': 0, 'entregados': 0, 'rechazados': 0,
                                     'efectividad': 0.0, 'tarifa': tarifa, 'paga': 0.0, 'estado': 'FUTURO'})
                    continue
                st = _stats_dia(cur, id_rep, f)
                n, paga, liq, pagados = _paga_dia(cur, id_rep, f, tarifa)
                if k == 6 and not (st['asignados'] or st['rechazados'] or n):
                    continue  # domingo solo con actividad
                dias.append({'dia': DIAS[k], 'fecha': f, 'asignados': st['asignados'], 'entregados': n,
                             'rechazados': st['rechazados'], 'efectividad': st['efectividad'],
                             'tarifa': round(paga / n, 2) if n else tarifa, 'paga': paga,
                             'estado': 'SIN_ENTREGAS' if not n else 'LIQUIDADO' if pagados == n else 'POR_LIQUIDAR'})
                for key, v in (('asignados', st['asignados']), ('entregados', n), ('rechazados', st['rechazados']),
                               ('paga', paga), ('liquidado', liq)):
                    tot[key] += v
            cur.execute("""SELECT COALESCE(SUM(bono_adicional), 0), COALESCE(SUM(descuentos), 0) FROM cortes_caja
                           WHERE id_repartidor = ? AND fecha_corte BETWEEN ? AND ?""", (id_rep, lunes.isoformat(), dias[-1]['fecha']))
            bonos, descs = cur.fetchone()
            tot.update(paga=round(tot['paga'], 2), liquidado=round(tot['liquidado'], 2),
                       efectividad=round(tot['entregados'] / tot['asignados'] * 100, 1) if tot['asignados'] else 0.0,
                       pendiente=round(tot['paga'] - tot['liquidado'], 2), bonos=round(bonos, 2), descuentos=round(descs, 2),
                       neto=round(tot['paga'] + bonos - descs, 2))
            n, paga, _, _ = _paga_dia(cur, id_rep, hoy_, tarifa)
            return self._send_json(200, {'ok': True, 'repartidor': {'id_usuario': id_rep, 'nombre': rep['nombre']},
                                         'semana_inicio': lunes.isoformat(), 'semana_fin': dias[-1]['fecha'], 'dias': dias,
                                         'totales': tot, 'hoy': {'entregados': n, 'paga': paga}})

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

        return self._send_json(404, {'ok': False, 'mensaje': 'Ruta API no encontrada'})

    def _login(self, body, cur):
        identificador = _s(body, 'identificador').lower()
        password = body.get('password')
        if not identificador or not isinstance(password, str) or not password or len(password) > MAX_PASSWORD:
            return self._send_json(400, {'ok': False, 'mensaje': 'Identificador y contraseña obligatorios'})

        clave = (self.client_address[0], identificador)
        if bloqueado(clave):
            return self._send_json(429, {'ok': False, 'mensaje': 'Demasiados intentos fallidos. Intente de nuevo en unos minutos'})

        cur.execute('''
            SELECT u.*, r.nombre_rol
            FROM usuarios u
            JOIN roles r ON u.id_rol = r.id_rol
            WHERE lower(u.email) = ? OR lower(u.matricula_empleado) = ?
        ''', (identificador, identificador))
        user = cur.fetchone()

        # Hash ficticio para usuarios inexistentes: mismo costo y mismo mensaje
        ok, legado = verify_password(password, user['password_hash'] if user else DUMMY_HASH)
        if not user or not ok:
            registrar_fallo(clave)
            return self._send_json(401, {'ok': False, 'mensaje': 'Credenciales incorrectas (Usuario o contraseña no válidos)'})

        u_dict = dict(user)
        if not u_dict['activo']:
            return self._send_json(403, {'ok': False, 'mensaje': 'Cuenta desactivada por administración'})
        limpiar_fallos(clave)

        nuevo_hash = hash_password(password) if legado else None  # rehash transparente, también fuera del bloqueo
        cur.execute('BEGIN IMMEDIATE')
        if legado:  # el indicador debe_cambiar_password no se toca; si la contraseña cambió entretanto no se pisa
            cur.execute('UPDATE usuarios SET password_hash = ? WHERE id_usuario = ? AND password_hash = ?', (nuevo_hash, u_dict['id_usuario'], user['password_hash']))
        ahora = time.time()
        cur.execute('DELETE FROM sesiones WHERE expira < ?', (ahora,))
        token = secrets.token_urlsafe(32)
        cur.execute('INSERT INTO sesiones (token_hash, id_usuario, expira) VALUES (?, ?, ?)',
                    (hashlib.sha256(token.encode('utf-8')).hexdigest(), u_dict['id_usuario'], ahora + SESION_SEGUNDOS))

        cur.execute('COMMIT')
        return self._send_json(200, {
            'ok': True,
            'mensaje': 'Autenticación exitosa',
            'token': token,
            'usuario': self._usuario_json(u_dict)
        })

    # ----------------------------------------------------------------- POST
    def _post(self, path, body, cur):
        conn = self.conn
        uid = self.user['id_usuario'] if self.user else None

        if path == '/api/auth/logout':
            cur.execute('DELETE FROM sesiones WHERE token_hash = ?', (self.token_hash,))
            return self._send_json(200, {'ok': True, 'mensaje': 'Sesión cerrada'})

        elif path == '/api/auth/cambiar-password':
            actual, nueva = body.get('password_actual'), body.get('password_nueva')
            if not isinstance(actual, str) or not isinstance(nueva, str) or not actual or not nueva:
                raise ApiError(400, 'password_actual y password_nueva son obligatorios')
            clave = (self.client_address[0], f'cambiar-password:{uid}')
            if bloqueado(clave):
                raise ApiError(429, 'Demasiados intentos fallidos. Intente de nuevo en unos minutos')
            cur.execute('SELECT password_hash FROM usuarios WHERE id_usuario = ?', (uid,))
            if not verify_password(actual, cur.fetchone()['password_hash'])[0]:
                registrar_fallo(clave)
                raise ApiError(400, 'La contraseña actual es incorrecta')
            limpiar_fallos(clave)
            if not MIN_PASSWORD <= len(nueva) <= MAX_PASSWORD:
                raise ApiError(400, f'La contraseña nueva debe tener entre {MIN_PASSWORD} y {MAX_PASSWORD} caracteres')
            if nueva == actual:
                raise ApiError(400, 'La contraseña nueva debe ser distinta de la actual')
            cur.execute('UPDATE usuarios SET password_hash = ?, debe_cambiar_password = 0 WHERE id_usuario = ?', (hash_password(nueva), uid))
            cur.execute('DELETE FROM sesiones WHERE id_usuario = ? AND token_hash != ?', (uid, self.token_hash))
            return self._send_json(200, {'ok': True, 'mensaje': 'Contraseña actualizada'})

        elif path == '/api/usuarios':
            # Solo el Administrador crea usuarios desde la web
            matricula = _s(body, 'matricula_empleado').upper()
            nombre = _s(body, 'nombre')
            apellidos = _s(body, 'apellidos')
            email = _s(body, 'email').lower()
            password = body.get('password')
            id_rol = _i(body.get('id_rol'), 'id_rol', default=3)
            telefono = _s(body, 'telefono')
            agencia = _s(body, 'agencia_asignada') or 'BDO'

            if not matricula or not nombre or not email:
                raise ApiError(400, 'Matrícula, nombre y correo son obligatorios')
            if not re.fullmatch(r'[^@\s]+@[^@\s]+', email):
                raise ApiError(400, 'Correo no válido')
            if id_rol not in (OPERADOR, REPARTIDOR):
                raise ApiError(400, 'id_rol debe ser 2 (Operador) o 3 (Repartidor)')
            if agencia not in AGENCIAS:
                raise ApiError(400, 'Agencia no válida (Biker, Juquila o BDO)')
            if not isinstance(password, str) or not MIN_PASSWORD <= len(password) <= MAX_PASSWORD:
                raise ApiError(400, f'La contraseña es obligatoria ({MIN_PASSWORD} a {MAX_PASSWORD} caracteres)')
            if id_rol == REPARTIDOR:
                tarifa = round(_f(body.get('tarifa_paquete'), 'tarifa_paquete', 0.0), 2)
                if not 0 < tarifa <= 1000:
                    raise ApiError(400, 'La tarifa por paquete debe ser mayor a 0 y máximo 1000')
            else:
                tarifa = 0.0

            try:
                cur.execute('''
                    INSERT INTO usuarios (matricula_empleado, nombre, apellidos, email, password_hash, telefono, id_rol, tarifa_paquete, agencia_asignada, activo, debe_cambiar_password)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 1)
                ''', (matricula, nombre, apellidos, email, hash_password(password), telefono, id_rol, tarifa, agencia))
                return self._send_json(201, {
                    'ok': True,
                    'mensaje': f'Usuario/Repartidor [{matricula}] registrado exitosamente en Agencia [{agencia}]',
                    'id_usuario': cur.lastrowid
                })
            except sqlite3.IntegrityError:
                raise ApiError(409, 'Ya existe un usuario con esta matrícula o correo')

        elif path == '/api/paquetes/lote':
            # Recepción por Lote de Agencia (Biker, Juquila, BDO)
            agencia = _s(body, 'agencia') or 'BDO'
            if agencia not in AGENCIAS:
                raise ApiError(400, 'Agencia no válida (Biker, Juquila o BDO)')
            cantidad = _i(body.get('cantidad'), 'cantidad', default=0)
            if cantidad <= 0 or cantidad > 500:
                raise ApiError(400, 'La cantidad debe ser entre 1 y 500 paquetes')

            id_rep = _i(body.get('id_repartidor'), 'id_repartidor', default=0) or None
            if id_rep:
                self._asignable(cur, id_rep)
            zona = _s(body, 'zona') or 'Ixtapaluca Centro'
            estado_ini = 'ASIGNADO' if id_rep else 'EN_BODEGA'

            # Generar prefijo según agencia
            pfx = {'Biker': 'BIK', 'Juquila': 'JUQ', 'BDO': 'BDO'}[agencia]
            timestamp_base = int(time.time()) % 1000000
            while True:  # folios únicos aunque haya otro lote en el mismo segundo (la escritura está serializada)
                cur.execute('SELECT 1 FROM paquetes WHERE codigo_guia LIKE ?', (f'ML-{pfx}-{timestamp_base:06d}-%',))
                if not cur.fetchone():
                    break
                timestamp_base = (timestamp_base + 1) % 1000000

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
                nuevos_paquetes.append(codigo_guia)
                _bitacora(cur, cur.lastrowid, None, estado_ini, uid, f'Recepción de lote de {cantidad} paquetes de Agencia {agencia}', id_rep)

            return self._send_json(201, {
                'ok': True,
                'mensaje': f'Se ingresaron exitosamente {cantidad} paquetes de la agencia {agencia} ({estado_ini})',
                'cantidad': cantidad,
                'agencia': agencia,
                'estado': estado_ini,
                'guia_muestra': nuevos_paquetes[0]
            })

        elif path == '/api/paquetes':
            # Registro / Escaneo individual de guía Mercado Libre
            guia = _s(body, 'codigo_guia').upper()
            remitente = _s(body, 'remitente') or 'Mercado Libre Fulfillment FCD02'
            destinatario = _s(body, 'destinatario')
            direccion = _s(body, 'direccion_entrega')
            cp = _s(body, 'codigo_postal') or '56530'
            zona = _s(body, 'zona') or 'Ixtapaluca Centro'
            agencia = _s(body, 'agencia') or 'BDO'
            if agencia not in AGENCIAS:
                raise ApiError(400, 'Agencia no válida (Biker, Juquila o BDO)')
            etiqueta = _s(body, 'etiqueta_ruta') or '#DC211_64'
            hub = _s(body, 'hub_estacion') or 'SMX2'
            id_rep = _i(body.get('id_repartidor'), 'id_repartidor', default=0) or None

            if not guia or not destinatario or not direccion:
                raise ApiError(400, 'El código de guía, destinatario y dirección son requeridos')
            if not RX_GUIA.fullmatch(guia):
                raise ApiError(400, 'Código de guía no válido (1 a 64 caracteres: letras, números, punto, guion)')
            if id_rep:
                self._asignable(cur, id_rep)

            estado_ini = 'ASIGNADO' if id_rep else 'EN_BODEGA'

            try:
                cur.execute('''
                    INSERT INTO paquetes (
                        codigo_guia, remitente, destinatario, direccion_entrega, codigo_postal, zona,
                        id_repartidor, estado_paquete, agencia, etiqueta_ruta, hub_estacion
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (guia, remitente, destinatario, direccion, cp, zona, id_rep, estado_ini, agencia, etiqueta, hub))
                pk_id = cur.lastrowid
                _bitacora(cur, pk_id, None, estado_ini, uid, f'Recepción e ingreso de guía ML a Agencia {agencia}', id_rep)
                return self._send_json(201, {
                    'ok': True,
                    'mensaje': f'Paquete [{guia}] registrado exitosamente en Agencia {agencia} ({estado_ini})',
                    'id_paquete': pk_id,
                    'guia': guia
                })
            except sqlite3.IntegrityError:
                raise ApiError(409, f'La guía [{guia}] ya se encuentra registrada en el inventario')

        elif path == '/api/asistencia':
            id_u = _i(body.get('id_usuario'), 'id_usuario')
            estado = _s(body, 'estado') or 'PRESENTE'
            if estado not in ESTADOS_ASISTENCIA:
                raise ApiError(400, 'Estado de asistencia no válido (PRESENTE, RETARDO, FALTA o JUSTIFICANTE)')
            fecha = _fecha(body.get('fecha'))
            h_in = _s(body, 'hora_entrada')
            h_in = _hora(h_in, 'hora_entrada') if h_in else None
            h_out = _s(body, 'hora_salida')
            h_out = _hora(h_out, 'hora_salida') if h_out else None
            obs = _s(body, 'observaciones', None)
            cur.execute('SELECT 1 FROM usuarios WHERE id_usuario = ?', (id_u,))
            if not cur.fetchone():
                raise ApiError(400, 'Usuario no encontrado')
            por_defecto = datetime.now().strftime('%H:%M:%S') if estado in ('PRESENTE', 'RETARDO') else None
            # upsert: lo no enviado conserva su valor (la hora de entrada solo se rellena si faltaba)
            cur.execute('''
                INSERT INTO asistencia (id_usuario, fecha, hora_entrada, hora_salida, estado, observaciones)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(id_usuario, fecha) DO UPDATE SET
                    estado = excluded.estado,
                    hora_entrada = CASE WHEN ? THEN excluded.hora_entrada ELSE COALESCE(hora_entrada, excluded.hora_entrada) END,
                    hora_salida = COALESCE(excluded.hora_salida, hora_salida),
                    observaciones = COALESCE(excluded.observaciones, observaciones)
            ''', (id_u, fecha, h_in or por_defecto, h_out, estado, obs, 1 if h_in else 0))
            return self._send_json(200, {'ok': True, 'mensaje': f'Asistencia actualizada a [{estado}]'})

        elif path == '/api/cortes':
            # Los importes los calcula el servidor; del cuerpo solo se aceptan bono, descuentos y observaciones
            id_rep = _i(body.get('id_repartidor'), 'id_repartidor')
            fecha = _fecha(body.get('fecha_corte'), 'fecha_corte')
            bono, desc = _monto(body.get('bono_adicional'), 'bono_adicional'), _monto(body.get('descuentos'), 'descuentos')
            corte = crear_corte(cur, uid, id_rep, fecha, bono, desc, _s(body, 'observaciones'))
            return self._send_json(201, {'ok': True, 'mensaje': f"Corte liquidado por ${corte['total_pagar']:,.2f} MXN",
                                         'total_pagar': corte['total_pagar'], 'corte': corte})

        elif path == '/api/cortes/liquidar-todo':
            fecha = _fecha(body.get('fecha'))
            cur.execute('SELECT id_usuario FROM usuarios WHERE id_rol = 3 ORDER BY id_usuario')
            cantidad, total, omitidos = 0, 0.0, []
            for (id_rep,) in cur.fetchall():
                c = calcular_corte(cur, id_rep, fecha)
                if not c['ids']:
                    continue
                cur.execute('SELECT 1 FROM cortes_caja WHERE id_repartidor = ? AND fecha_corte = ?', (id_rep, fecha))
                if cur.fetchone():
                    omitidos.append({'id_usuario': id_rep, 'nombre': c['repartidor']['nombre'], 'motivo': 'Ya existe un corte para esta fecha'})
                    continue
                total += crear_corte(cur, uid, id_rep, fecha, 0.0, 0.0, '')['total_pagar']
                cantidad += 1
            return self._send_json(200, {'ok': True, 'fecha': fecha, 'cantidad': cantidad, 'total': round(total, 2), 'omitidos': omitidos})

        elif re.fullmatch(r'/api/usuarios/[0-9]{1,10}/restablecer-password', path):
            return self._post_restablecer(int(path.split('/')[3]), body, cur)

        return self._send_json(404, {'ok': False, 'mensaje': 'Endpoint no encontrado'})

    # ---------------------------------------------------------------- PATCH
    def _aplicar_estado(self, cur, pk, nuevo, body):
        """Única vía de cambio de estado manual (estatus y rechazar): matriz de transiciones, permisos y motivo"""
        ant, rol = pk['estado_paquete'], self.user['id_rol']
        if nuevo not in ESTADOS:
            raise ApiError(400, 'Estado no válido')
        if (ant, nuevo) not in TRANSICIONES:
            raise ApiError(409, f'Transición no permitida: {ant} → {nuevo}')
        if (nuevo in SOLO_STAFF and rol == REPARTIDOR) or (ant == 'ENTREGADO' and rol != ADMIN):
            raise ApiError(403, 'No tiene permisos para esta transición')
        motivo = _motivo(body) if nuevo in NECESITA_MOTIVO or ant == 'ENTREGADO' else _s(body, 'motivo_incidencia')
        if ant == 'ENTREGADO' and pk['id_corte'] is not None:
            raise ApiError(409, 'El paquete ya fue liquidado en un corte; no se puede revertir la entrega')
        ahora = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cur.execute('''UPDATE paquetes SET estado_paquete = ?, motivo_incidencia = COALESCE(?, motivo_incidencia),
                       fecha_entrega = CASE WHEN ? = 'ENTREGADO' THEN ? WHEN ? = 'EN_RUTA' THEN NULL ELSE fecha_entrega END,
                       fecha_rechazo = CASE WHEN ? IN ('RECHAZADO', 'NO_ENTREGADO') THEN ? ELSE fecha_rechazo END,
                       id_repartidor = CASE WHEN ? = 'EN_BODEGA' THEN NULL ELSE id_repartidor END
                       WHERE id_paquete = ?''',
                    (nuevo, motivo or None, nuevo, ahora, nuevo, nuevo, ahora, nuevo, pk['id_paquete']))
        # la bitácora guarda quién tenía el paquete en el momento del movimiento
        _bitacora(cur, pk['id_paquete'], ant, nuevo, self.user['id_usuario'],
                  f'Cambio de estado a {nuevo}' + (f': {motivo}' if motivo else ''),
                  None if nuevo == 'EN_BODEGA' else pk['id_repartidor'])

    def _patch(self, path, body, cur):
        uid = self.user['id_usuario']
        id_pk = path.split('/')[3]

        if path.startswith('/api/usuarios/'):
            return self._patch_usuario(path, body, cur)

        # 1. Asignar paquete a repartidor
        if path.endswith('/asignar'):
            id_rep = _i(body.get('id_repartidor'), 'id_repartidor')
            pk = self._paquete(cur, id_pk)
            if pk['estado_paquete'] not in ('EN_BODEGA', 'ASIGNADO'):
                raise ApiError(409, f"No se puede asignar un paquete en estado {pk['estado_paquete']}")
            nombre_rep = self._asignable(cur, id_rep)
            cur.execute("UPDATE paquetes SET id_repartidor = ?, estado_paquete = 'ASIGNADO' WHERE id_paquete = ?", (id_rep, pk['id_paquete']))
            _bitacora(cur, pk['id_paquete'], pk['estado_paquete'], 'ASIGNADO', uid, f'Asignado a ruta con {nombre_rep}', id_rep)
            return self._send_json(200, {'ok': True, 'mensaje': f'Paquete asignado exitosamente a {nombre_rep}'})

        # 2. Reportar RECHAZO por repartidor (o escanear código de rechazado)
        elif path.endswith('/rechazar'):
            pk = self._paquete(cur, id_pk)
            self._aplicar_estado(cur, pk, 'RECHAZADO', body)
            return self._send_json(200, {
                'ok': True,
                'mensaje': f'Paquete [{pk["codigo_guia"]}] marcado como RECHAZADO y registrado en bodega',
                'guia': pk['codigo_guia'],
                'estado': 'RECHAZADO'
            })

        # 3. Reasignar paquete de bodega para siguiente día / nueva ruta
        elif path.endswith('/reasignar'):
            id_nuevo_rep = _i(body.get('id_repartidor'), 'id_repartidor')
            pk = self._paquete(cur, id_pk)
            ant = pk['estado_paquete']
            if ant not in ('RECHAZADO', 'NO_ENTREGADO', 'EN_BODEGA'):
                raise ApiError(409, f'No se puede reasignar un paquete en estado {ant}')
            nombre_rep = self._asignable(cur, id_nuevo_rep)
            cur.execute('''UPDATE paquetes SET id_repartidor = ?, estado_paquete = 'ASIGNADO',
                           reasignado = reasignado + ? WHERE id_paquete = ?''',
                        (id_nuevo_rep, 0 if ant == 'EN_BODEGA' else 1, pk['id_paquete']))
            _bitacora(cur, pk['id_paquete'], ant, 'ASIGNADO', uid, f'Reasignado para segundo intento de entrega a {nombre_rep}', id_nuevo_rep)
            return self._send_json(200, {
                'ok': True,
                'mensaje': f'Paquete [{pk["codigo_guia"]}] reasignado exitosamente a {nombre_rep} para nueva ruta'
            })

        # 4. Actualización general de estatus
        elif path.endswith('/estatus'):
            nuevo_estado = _s(body, 'nuevo_estado')
            if not nuevo_estado:
                raise ApiError(400, 'nuevo_estado es obligatorio')
            self._aplicar_estado(cur, self._paquete(cur, id_pk), nuevo_estado, body)
            return self._send_json(200, {'ok': True, 'mensaje': f'Estatus actualizado a [{nuevo_estado}]'})

        return self._send_json(404, {'ok': False, 'mensaje': 'Ruta PATCH no encontrada'})

    # ------------------------------------------------------------ usuarios
    @staticmethod
    def _usuario_admin(cur, id_u):
        cur.execute('''SELECT u.id_usuario, u.matricula_empleado, u.nombre, u.apellidos, u.email, u.telefono, u.tarifa_paquete,
                       u.agencia_asignada, u.activo, u.id_rol, r.nombre_rol FROM usuarios u JOIN roles r ON r.id_rol = u.id_rol
                       WHERE u.id_usuario = ?''', (id_u,))
        u = cur.fetchone()
        if not u:
            raise ApiError(404, 'Usuario no encontrado')
        return dict(u)

    def _put(self, path, body, cur):
        id_u = int(path.split('/')[3])
        u = self._usuario_admin(cur, id_u)
        campos = {}
        for k in ('nombre', 'apellidos'):
            if k in body:
                campos[k] = _s(body, k)
                if not campos[k]:
                    raise ApiError(400, f'{k} no puede estar vacío')
        if 'email' in body:
            campos['email'] = _s(body, 'email').lower()
            if not re.fullmatch(r'[^@\s]+@[^@\s]+', campos['email']):
                raise ApiError(400, 'Correo no válido')
        if 'telefono' in body:
            campos['telefono'] = _s(body, 'telefono')
        if 'agencia_asignada' in body:
            campos['agencia_asignada'] = _s(body, 'agencia_asignada')
            if campos['agencia_asignada'] not in AGENCIAS:
                raise ApiError(400, 'Agencia no válida (Biker, Juquila o BDO)')
        if 'tarifa_paquete' in body:
            tarifa = _f(body['tarifa_paquete'], 'tarifa_paquete', None)
            if isinstance(body['tarifa_paquete'], bool) or tarifa is None or not 0 < tarifa <= 1000:
                raise ApiError(400, 'La tarifa por paquete debe ser mayor a 0 y máximo 1000')
            if u['id_rol'] == REPARTIDOR:  # solo los repartidores tienen tarifa
                campos['tarifa_paquete'] = round(tarifa, 2)
        if not campos:
            raise ApiError(400, 'No hay campos válidos para actualizar')
        try:
            cur.execute(f"UPDATE usuarios SET {', '.join(k + ' = ?' for k in campos)} WHERE id_usuario = ?", (*campos.values(), id_u))
        except sqlite3.IntegrityError:
            raise ApiError(409, 'Ya existe un usuario con ese correo')
        return self._send_json(200, {'ok': True, 'mensaje': 'Usuario actualizado', 'usuario': self._usuario_admin(cur, id_u)})

    def _patch_usuario(self, path, body, cur):
        id_u = int(path.split('/')[3])
        self._usuario_admin(cur, id_u)
        if id_u == self.user['id_usuario']:
            raise ApiError(403, 'No puede realizar esta operación sobre su propio usuario')
        if path.endswith('/estado'):
            activo = body.get('activo')
            if not isinstance(activo, bool):
                raise ApiError(400, 'activo debe ser true o false')
            if not activo:
                cur.execute("SELECT COUNT(*) FROM paquetes WHERE id_repartidor = ? AND estado_paquete IN ('ASIGNADO', 'EN_RUTA')", (id_u,))
                if cur.fetchone()[0]:
                    raise ApiError(409, 'El repartidor tiene paquetes ASIGNADO o EN_RUTA; reasígnelos antes de desactivarlo')
                cur.execute('DELETE FROM sesiones WHERE id_usuario = ?', (id_u,))
            cur.execute('UPDATE usuarios SET activo = ? WHERE id_usuario = ?', (int(activo), id_u))
            return self._send_json(200, {'ok': True, 'mensaje': 'Usuario activado' if activo else 'Usuario desactivado',
                                         'usuario': self._usuario_admin(cur, id_u)})
        return self._send_json(404, {'ok': False, 'mensaje': 'Ruta PATCH no encontrada'})

    def _post_restablecer(self, id_u, body, cur):
        self._usuario_admin(cur, id_u)
        if id_u == self.user['id_usuario']:
            raise ApiError(403, 'Use cambiar-password para su propia contraseña')
        password = body.get('password')
        if not isinstance(password, str) or not MIN_PASSWORD <= len(password) <= MAX_PASSWORD:
            raise ApiError(400, f'La contraseña es obligatoria ({MIN_PASSWORD} a {MAX_PASSWORD} caracteres)')
        cur.execute('UPDATE usuarios SET password_hash = ?, debe_cambiar_password = 1 WHERE id_usuario = ?', (hash_password(password), id_u))
        cur.execute('DELETE FROM sesiones WHERE id_usuario = ?', (id_u,))
        return self._send_json(200, {'ok': True, 'mensaje': 'Contraseña restablecida; el usuario deberá cambiarla al iniciar sesión'})

def run():
    init_database(demo='--demo' in sys.argv[1:])
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    with http.server.ThreadingHTTPServer((HOST, PORT), RequestHandler) as httpd:
        print("=================================================================")
        print(f"[START] SISTEMA WEB DE GESTION LOGISTICA MERCADO LIBRE - TESI")
        print(f"[WEB] Servidor Web & API corriendo en: http://localhost:{PORT}")
        print(f"[DB]  Base de datos activa: SQLite ('{DB_FILE}')")
        print(f"[AGENCIAS] Biker | Juquila | BDO - Control de Rechazos & Reasignacion")
        print("=================================================================")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor detenido por el usuario.")
            httpd.server_close()

if __name__ == '__main__':
    run()
