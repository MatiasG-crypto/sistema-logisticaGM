"""Pruebas del servidor: levantan el manejador real en un puerto libre con una BD temporal.
Ejecutar desde esta carpeta:  python -m unittest
"""
import hashlib
import http.client
import http.server
import json
import os
import sqlite3
import tempfile
import threading
import time
import socket
import statistics
import sys
import unittest
import urllib.parse
from datetime import date, timedelta
from unittest import mock

import server

server.SCRYPT_N = 2 ** 4  # solo para pruebas rápidas; el hash es autodescriptivo
PWD = 'Admin1234#'


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        server.DB_FILE = os.path.join(self.tmp.name, 'test.db')
        server._fallos.clear()
        server.init_database(demo=True)
        self.httpd = http.server.ThreadingHTTPServer(('127.0.0.1', 0), server.RequestHandler)
        self.httpd.daemon_threads = True
        threading.Thread(target=self.httpd.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        self.port = self.httpd.server_address[1]

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.tmp.cleanup()

    # -- utilidades
    def req(self, method, path, body=None, token=None, raw=None, headers=None):
        h = dict(headers or {})
        if token:
            h['Authorization'] = f'Bearer {token}'
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        if data is not None:
            h['Content-Type'] = 'application/json'
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=10)
        c.request(method, path, body=data, headers=h)
        r = c.getresponse()
        txt = r.read()
        c.close()
        try:
            js = json.loads(txt)
        except ValueError:
            js = None
        return r.status, js, r

    def login(self, ident, pwd=PWD):
        s, js, _ = self.req('POST', '/api/auth/login', {'identificador': ident, 'password': pwd})
        self.assertEqual(s, 200, js)
        return js['token']

    def db(self, sql, args=()):
        c = server.get_conn()
        rows = c.execute(sql, args).fetchall()
        c.commit()
        c.close()
        return rows

    def tokens(self):
        return {'adm': self.login('admin@bdo.com.mx'), 'ope': self.login('operador@bdo.com.mx'),
                'rep1': self.login('repartidor1@bdo.com.mx'), 'rep2': self.login('repartidor2@bdo.com.mx')}


class TestDatos(Base):
    def test_reinicio_conserva_datos_y_bitacora(self):
        t = self.login('admin@bdo.com.mx')
        s, js, _ = self.req('POST', '/api/paquetes', {'codigo_guia': 'x1', 'destinatario': 'd', 'direccion_entrega': 'dir'}, t)
        self.assertEqual(s, 201)
        antes = [tuple(r) for r in self.db('SELECT * FROM paquetes ORDER BY id_paquete')]
        n_bit = self.db('SELECT COUNT(*) FROM bitacora_movimientos')[0][0]
        self.db("UPDATE usuarios SET nombre='Cambiado' WHERE id_usuario=2")
        server.init_database(demo=True)  # "reinicio"
        self.assertEqual(antes, [tuple(r) for r in self.db('SELECT * FROM paquetes ORDER BY id_paquete')])
        self.assertEqual(n_bit, self.db('SELECT COUNT(*) FROM bitacora_movimientos')[0][0])
        self.assertEqual('Cambiado', self.db('SELECT nombre FROM usuarios WHERE id_usuario=2')[0][0])
        self.assertEqual(0, self.db('SELECT COUNT(*) FROM bitacora_movimientos b LEFT JOIN paquetes p USING(id_paquete) WHERE p.id_paquete IS NULL')[0][0])

    def test_sin_demo_solo_admin(self):
        server.DB_FILE = os.path.join(self.tmp.name, 'limpia.db')
        os.environ['ADMIN_PASSWORD'] = 'ClaveInicial99'
        try:
            server.init_database()
        finally:
            del os.environ['ADMIN_PASSWORD']
        self.assertEqual(['ADM-001'], [r[0] for r in self.db('SELECT matricula_empleado FROM usuarios')])
        self.assertEqual(1, self.db('SELECT debe_cambiar_password FROM usuarios')[0][0])
        self.assertEqual(0, self.db('SELECT COUNT(*) FROM paquetes')[0][0] + self.db('SELECT COUNT(*) FROM asistencia')[0][0])
        s, js, _ = self.req('POST', '/api/auth/login', {'identificador': 'ADM-001', 'password': 'ClaveInicial99'})
        self.assertEqual((s, js['usuario']['debe_cambiar_password']), (200, True))

    def test_migracion_marca_legados(self):
        p = os.path.join(self.tmp.name, 'vieja.db')
        c = sqlite3.connect(p)
        c.execute('CREATE TABLE usuarios (id_usuario INTEGER PRIMARY KEY AUTOINCREMENT, matricula_empleado TEXT UNIQUE NOT NULL, nombre TEXT NOT NULL, apellidos TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, telefono TEXT, id_rol INTEGER NOT NULL, tarifa_paquete REAL NOT NULL DEFAULT 18.00, agencia_asignada TEXT DEFAULT "BDO", activo INTEGER DEFAULT 1, created_at TEXT)')
        c.execute("INSERT INTO usuarios (matricula_empleado,nombre,apellidos,email,password_hash,id_rol) VALUES ('A','a','b','a@x',?,1)", (hashlib.sha256(b'x').hexdigest(),))
        c.commit(); c.close()
        server.DB_FILE = p
        server.init_database()
        self.assertEqual(1, self.db('SELECT debe_cambiar_password FROM usuarios')[0][0])
        self.assertEqual(1, self.db('SELECT COUNT(*) FROM usuarios')[0][0])


class TestAuth(Base):
    def test_sin_token_401_y_rutas_publicas(self):
        for m, p in [('GET', '/api/paquetes'), ('GET', '/api/usuarios'), ('POST', '/api/paquetes'), ('GET', '/api/desconocida'),
                     ('PATCH', '/api/paquetes/1/estatus'), ('GET', '/api/dashboard/metricas')]:
            self.assertEqual(self.req(m, p, {} if m != 'GET' else None)[0], 401, (m, p))
        self.assertEqual(self.req('GET', '/api/paquetes', token='basura')[0], 401)
        self.assertEqual(self.req('GET', '/api/health')[0], 200)

    def test_roles_403(self):
        t = self.tokens()
        casos = [
            ('ope', 'GET', '/api/usuarios'), ('ope', 'POST', '/api/usuarios'), ('ope', 'GET', '/api/cortes'),
            ('ope', 'POST', '/api/cortes'), ('ope', 'GET', '/api/dashboard/metricas'),
            ('ope', 'GET', '/api/cortes/calcular-preliminar?id_repartidor=3'),
            ('rep1', 'GET', '/api/usuarios'), ('rep1', 'GET', '/api/dashboard/metricas'), ('rep1', 'POST', '/api/paquetes'),
            ('rep1', 'POST', '/api/paquetes/lote'), ('rep1', 'PATCH', '/api/paquetes/1/asignar'),
            ('rep1', 'PATCH', '/api/paquetes/1/reasignar'), ('rep1', 'GET', '/api/asistencia'), ('rep1', 'POST', '/api/asistencia'),
            ('rep1', 'GET', '/api/bodega/rechazados'), ('rep1', 'GET', '/api/agencias/resumen'),
            ('rep1', 'GET', '/api/usuarios/repartidores-activos'), ('rep1', 'GET', '/api/cortes'), ('rep1', 'POST', '/api/cortes'),
        ]
        for rol, m, p in casos:
            self.assertEqual(self.req(m, p, {} if m != 'GET' else None, t[rol])[0], 403, (rol, m, p))
        # el operador no ve tarifas
        s, js, _ = self.req('GET', '/api/usuarios/repartidores-activos', token=t['ope'])
        self.assertEqual(s, 200)
        self.assertTrue(all('tarifa_paquete' not in r for r in js['repartidores']))
        s, js, _ = self.req('GET', '/api/usuarios/repartidores-activos', token=t['adm'])
        self.assertTrue(all('tarifa_paquete' in r for r in js['repartidores']))
        self.assertEqual(self.req('GET', '/api/desconocida', token=t['adm'])[0], 404)

    def test_repartidor_solo_ve_lo_suyo(self):
        t = self.tokens()
        ajeno = self.db("SELECT id_paquete FROM paquetes WHERE id_repartidor=4 AND estado_paquete='EN_RUTA'")[0][0]
        propio = self.db("SELECT id_paquete FROM paquetes WHERE id_repartidor=3 AND estado_paquete='EN_RUTA'")[0][0]
        # el filtro de la query se ignora
        s, js, _ = self.req('GET', '/api/paquetes?id_repartidor=4', token=t['rep1'])
        self.assertTrue(js['paquetes'] and all(p['id_repartidor'] == 3 for p in js['paquetes']))
        for m, suf, b in [('GET', 'historial', None), ('PATCH', 'estatus', {'nuevo_estado': 'ENTREGADO'}),
                          ('PATCH', 'rechazar', {'motivo_incidencia': 'x'})]:
            esperado = 404 if m == 'GET' else 403
            self.assertEqual(self.req(m, f'/api/paquetes/{ajeno}/{suf}', b, t['rep1'])[0], esperado, suf)
        self.assertEqual(self.db('SELECT estado_paquete FROM paquetes WHERE id_paquete=?', (ajeno,))[0][0], 'EN_RUTA')
        # el repartidor no puede hacer movimientos de paquetes (solo Admin / Operador)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{propio}/estatus', {'nuevo_estado': 'ENTREGADO'}, t['rep1'])[0], 403)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{propio}/rechazar', {'motivo_incidencia': 'Cliente ausente'}, t['rep1'])[0], 403)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{propio}/estatus', {'nuevo_estado': 'ENTREGADO'}, t['adm'])[0], 200)
        # preliminar: forzado al propio
        s, js, _ = self.req('GET', '/api/cortes/calcular-preliminar?id_repartidor=4', token=t['rep1'])
        self.assertEqual((s, js['repartidor']['id_usuario']), (200, 3))
        s, js, _ = self.req('GET', '/api/cortes/calcular-preliminar?id_repartidor=4', token=t['adm'])
        self.assertEqual(js['repartidor']['id_usuario'], 4)

    def test_sin_cors_ni_registro(self):
        s, js, r = self.req('GET', '/api/health')
        self.assertIsNone(r.getheader('Access-Control-Allow-Origin'))
        self.assertEqual(r.getheader('X-Content-Type-Options'), 'nosniff')
        self.assertEqual(r.getheader('Cache-Control'), 'no-store')
        self.assertNotEqual(self.req('OPTIONS', '/api/health')[0], 200)
        t = self.login('admin@bdo.com.mx')
        self.assertEqual(self.req('POST', '/api/auth/registro', {'matricula_empleado': 'Z', 'nombre': 'z', 'email': 'z@z'}, t)[0], 404)
        self.assertEqual(self.req('GET', '/')[0] in (200, 404), True)
        self.assertEqual(self.req('GET', '/..%2f..%2fserver.py')[0] in (301, 400, 404), True)

    def test_login_insensible_y_mensaje_unico(self):
        self.login('ADMIN@BDO.COM.MX')
        self.login('adm-001')
        a = self.req('POST', '/api/auth/login', {'identificador': 'admin@bdo.com.mx', 'password': 'mala'})
        b = self.req('POST', '/api/auth/login', {'identificador': 'nadie@x.com', 'password': 'mala'})
        self.assertEqual((a[0], b[0]), (401, 401))
        self.assertEqual(a[1], b[1])

    def test_legado_y_cambio_forzado(self):
        self.db("UPDATE usuarios SET password_hash=?, debe_cambiar_password=1 WHERE id_usuario=2", (hashlib.sha256(PWD.encode()).hexdigest(),))
        t = self.login('operador@bdo.com.mx')
        self.assertTrue(self.db('SELECT password_hash FROM usuarios WHERE id_usuario=2')[0][0].startswith('scrypt$'))  # rehash
        self.assertEqual(self.db('SELECT debe_cambiar_password FROM usuarios WHERE id_usuario=2')[0][0], 1)  # bandera intacta
        s, js, _ = self.req('GET', '/api/auth/perfil', token=t)
        self.assertEqual((s, js['usuario']['debe_cambiar_password']), (200, True))
        s, js, _ = self.req('GET', '/api/paquetes', token=t)
        self.assertEqual((s, js['codigo']), (403, 'CAMBIAR_PASSWORD'))
        otro = self.login('operador@bdo.com.mx')
        cp = lambda a, n: self.req('POST', '/api/auth/cambiar-password', {'password_actual': a, 'password_nueva': n}, t)[0]
        self.assertEqual(cp('incorrecta', 'NuevaClave123'), 400)
        self.assertEqual(cp(PWD, PWD), 400)
        self.assertEqual(cp(PWD, 'corta'), 400)
        self.assertEqual(cp(PWD, 'NuevaClave123'), 200)
        self.assertEqual(self.req('GET', '/api/paquetes', token=t)[0], 200)
        self.assertEqual(self.req('GET', '/api/auth/perfil', token=otro)[0], 401)  # otras sesiones cerradas
        self.assertEqual(self.req('POST', '/api/auth/login', {'identificador': 'operador@bdo.com.mx', 'password': PWD})[0], 401)
        self.login('operador@bdo.com.mx', 'NuevaClave123')

    def test_expiracion(self):
        t = self.login('admin@bdo.com.mx')
        self.assertEqual(self.req('GET', '/api/auth/perfil', token=t)[0], 200)
        self.db('UPDATE sesiones SET expira=?', (time.time() - 1,))
        self.assertEqual(self.req('GET', '/api/auth/perfil', token=t)[0], 401)
        self.login('admin@bdo.com.mx')  # purga las expiradas
        self.assertEqual(self.db('SELECT COUNT(*) FROM sesiones')[0][0], 1)

    def test_throttle(self):
        for _ in range(5):
            self.assertEqual(self.req('POST', '/api/auth/login', {'identificador': 'Admin@bdo.com.mx', 'password': 'mala'})[0], 401)
        self.assertEqual(self.req('POST', '/api/auth/login', {'identificador': 'admin@bdo.com.mx', 'password': PWD})[0], 429)
        self.assertEqual(self.req('POST', '/api/auth/login', {'identificador': 'operador@bdo.com.mx', 'password': PWD})[0], 200)

    def test_logout(self):
        t = self.login('admin@bdo.com.mx')
        self.assertEqual(self.req('POST', '/api/auth/logout', {}, t)[0], 200)
        self.assertEqual(self.req('GET', '/api/auth/perfil', token=t)[0], 401)

    def test_desactivacion(self):
        t = self.login('repartidor1@bdo.com.mx')
        self.db('UPDATE usuarios SET activo=0 WHERE id_usuario=3')
        self.assertEqual(self.req('GET', '/api/paquetes', token=t)[0], 401)
        self.assertEqual(self.req('POST', '/api/auth/login', {'identificador': 'repartidor1@bdo.com.mx', 'password': PWD})[0], 403)


class TestRobustez(Base):
    def test_json_y_limites(self):
        t = self.login('admin@bdo.com.mx')
        self.assertEqual(self.req('POST', '/api/paquetes', raw=b'{no json', token=t)[0], 400)
        self.assertEqual(self.req('POST', '/api/paquetes', raw=b'[1,2]', token=t)[0], 400)
        self.assertEqual(self.req('POST', '/api/auth/login', raw=b'{x')[0], 400)
        self.assertEqual(self.req('POST', '/api/paquetes', raw=b'x' * (1024 * 1024 + 10), token=t)[0], 413)
        self.assertEqual(self.req('GET', '/api/paquetes?id_repartidor=abc', token=t)[0], 400)
        self.assertEqual(self.req('POST', '/api/paquetes/lote', {'cantidad': 'mucho'}, t)[0], 400)
        self.assertEqual(self.req('POST', '/api/asistencia', {'id_usuario': 9999}, t)[0], 400)

    def test_error_interno_generico(self):
        t = self.login('admin@bdo.com.mx')
        orig = server.RequestHandler._get
        server.RequestHandler._get = lambda *a, **k: 1 / 0
        try:
            s, js, _ = self.req('GET', '/api/paquetes', token=t)
        finally:
            server.RequestHandler._get = orig
        self.assertEqual(s, 500)
        self.assertNotIn('division', json.dumps(js))

    def test_alta_usuarios_validaciones(self):
        t = self.login('admin@bdo.com.mx')
        ok = {'matricula_empleado': 'rep-9', 'nombre': 'N', 'apellidos': 'A', 'email': 'n@x.com', 'password': 'ClaveLarga1',
              'id_rol': 3, 'tarifa_paquete': 20, 'agencia_asignada': 'Biker'}
        for cambio in [{'id_rol': 1}, {'id_rol': 9}, {'tarifa_paquete': 0}, {'tarifa_paquete': 1001}, {'tarifa_paquete': 'x'},
                       {'agencia_asignada': 'Otra'}, {'password': None}, {'password': 'corta'}]:
            b = {**ok, **cambio}
            if b.get('password') is None:
                del b['password']
            self.assertEqual(self.req('POST', '/api/usuarios', b, t)[0], 400, cambio)
        s, js, _ = self.req('POST', '/api/usuarios', ok, t)
        self.assertEqual(s, 201)
        self.assertEqual(self.db('SELECT debe_cambiar_password FROM usuarios WHERE id_usuario=?', (js['id_usuario'],))[0][0], 1)
        self.assertEqual(self.req('POST', '/api/usuarios', ok, t)[0], 409)


class TestAuditoria(Base):
    def test_usuario_de_sesion_en_bitacora_y_cortes(self):
        t = self.tokens()
        # el cuerpo intenta suplantar a otro usuario
        s, js, _ = self.req('POST', '/api/paquetes', {'codigo_guia': 'a1', 'destinatario': 'd', 'direccion_entrega': 'x', 'id_usuario': 1}, t['ope'])
        self.assertEqual(s, 201)
        pid = js['id_paquete']
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{pid}/asignar', {'id_repartidor': 3, 'id_usuario': 1}, t['ope'])[0], 200)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{pid}/rechazar', {'id_usuario': 1, 'motivo_incidencia': 'Cliente ausente'}, t['ope'])[0], 200)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{pid}/reasignar', {'id_repartidor': 4}, t['adm'])[0], 200)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{pid}/estatus', {'nuevo_estado': 'EN_RUTA'}, t['adm'])[0], 200)
        usuarios = [r[0] for r in self.db('SELECT id_usuario FROM bitacora_movimientos WHERE id_paquete=? ORDER BY id_bitacora', (pid,))]
        self.assertEqual(usuarios, [2, 2, 2, 1, 1])
        # la bitácora guarda quién tenía el paquete en cada movimiento
        self.assertEqual([r[0] for r in self.db('SELECT id_repartidor FROM bitacora_movimientos WHERE id_paquete=? ORDER BY id_bitacora', (pid,))], [None, 3, 3, 4, 4])
        s, js, _ = self.req('POST', '/api/cortes', {'id_repartidor': 3, 'total_entregados': 2, 'id_administrador': 4}, t['adm'])
        self.assertEqual(s, 201)
        self.assertEqual(self.db('SELECT id_administrador FROM cortes_caja')[0][0], 1)


HOY = lambda: date.today().isoformat()
AYER = lambda: (date.today() - timedelta(days=1)).isoformat()
ESTADOS = ['EN_BODEGA', 'ASIGNADO', 'EN_RUTA', 'ENTREGADO', 'RECHAZADO', 'NO_ENTREGADO', 'DEVUELTO']
MOTIVO = 'motivo de prueba'


class Fase2(Base):
    """Utilidades comunes de la fase 2"""
    n = 0

    def paq(self, estado='EN_BODEGA', rep=None, entrega=None, corte=None):
        Fase2.n += 1
        guia = f'T{Fase2.n}-{time.monotonic_ns()}'
        self.db("""INSERT INTO paquetes (codigo_guia, destinatario, direccion_entrega, codigo_postal, zona, id_repartidor,
                   estado_paquete, fecha_entrega, id_corte) VALUES (?, 'd', 'dir', '1', 'z', ?, ?, ?, ?)""",
                (guia, rep, estado, entrega, corte))
        return self.db('SELECT id_paquete FROM paquetes WHERE codigo_guia=?', (guia,))[0][0]

    def estado(self, pid):
        return self.db('SELECT estado_paquete FROM paquetes WHERE id_paquete=?', (pid,))[0][0]

    def prelim(self, tok, rep, fecha=None):
        q = f'/api/cortes/calcular-preliminar?id_repartidor={rep}' + (f'&fecha={fecha}' if fecha else '')
        s, js, _ = self.req('GET', q, token=tok)
        self.assertEqual(s, 200, js)
        return js


class TestEstados(Fase2):
    def test_matriz_de_transiciones_completa(self):
        t = self.login('admin@bdo.com.mx')
        permitidas = {('ASIGNADO', 'EN_RUTA'), ('ENTREGADO', 'EN_RUTA')}
        permitidas |= {(a, b) for a in ('ASIGNADO', 'EN_RUTA') for b in ('ENTREGADO', 'RECHAZADO', 'NO_ENTREGADO')}
        permitidas |= {(a, 'EN_BODEGA') for a in ('RECHAZADO', 'NO_ENTREGADO')}
        permitidas |= {(a, 'DEVUELTO') for a in ('EN_BODEGA', 'RECHAZADO', 'NO_ENTREGADO')}
        for ant in ESTADOS:
            for nuevo in ESTADOS:
                pid = self.paq(ant, None if ant == 'EN_BODEGA' else 3, f'{HOY()} 10:00:00' if ant == 'ENTREGADO' else None)
                s, js, _ = self.req('PATCH', f'/api/paquetes/{pid}/estatus', {'nuevo_estado': nuevo, 'motivo_incidencia': MOTIVO}, t)
                self.assertEqual(s, 200 if (ant, nuevo) in permitidas else 409, (ant, nuevo, js))
                self.assertEqual(self.estado(pid), nuevo if (ant, nuevo) in permitidas else ant)
        pid = self.paq('EN_RUTA', 3)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{pid}/estatus', {'nuevo_estado': 'VOLANDO'}, t)[0], 400)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{pid}/estatus', {}, t)[0], 400)

    def test_motivo_obligatorio(self):
        t = self.tokens()
        for nuevo, ant in [('RECHAZADO', 'EN_RUTA'), ('NO_ENTREGADO', 'EN_RUTA'), ('DEVUELTO', 'RECHAZADO')]:
            pid = self.paq(ant, 3)
            for b in [{}, {'motivo_incidencia': 'abc'}, {'motivo_incidencia': '  ab  '}]:
                self.assertEqual(self.req('PATCH', f'/api/paquetes/{pid}/estatus', {'nuevo_estado': nuevo, **b}, t['adm'])[0], 400, (nuevo, b))
            self.assertEqual(self.req('PATCH', f'/api/paquetes/{pid}/estatus', {'nuevo_estado': nuevo, 'motivo_incidencia': '  válido  '}, t['adm'])[0], 200)
        pid = self.paq('EN_RUTA', 3)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{pid}/rechazar', {}, t['adm'])[0], 400)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{pid}/rechazar', {'motivo_incidencia': 'x'}, t['adm'])[0], 400)
        self.assertEqual(self.estado(pid), 'EN_RUTA')
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{pid}/rechazar', {'motivo_incidencia': 'Cliente ausente'}, t['adm'])[0], 200)
        # rechazar solo desde ASIGNADO o EN_RUTA
        for est in ['EN_BODEGA', 'ENTREGADO', 'RECHAZADO', 'DEVUELTO']:
            p2 = self.paq(est, 3)
            self.assertEqual(self.req('PATCH', f'/api/paquetes/{p2}/rechazar', {'motivo_incidencia': MOTIVO}, t['adm'])[0], 409, est)

    def test_permisos_por_transicion(self):
        t = self.tokens()
        p = self.paq('RECHAZADO', 3)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{p}/estatus', {'nuevo_estado': 'EN_BODEGA'}, t['rep1'])[0], 403)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{p}/estatus', {'nuevo_estado': 'DEVUELTO', 'motivo_incidencia': MOTIVO}, t['rep1'])[0], 403)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{p}/estatus', {'nuevo_estado': 'EN_BODEGA'}, t['ope'])[0], 200)
        self.assertIsNone(self.db('SELECT id_repartidor FROM paquetes WHERE id_paquete=?', (p,))[0][0])
        self.assertIsNone(self.db('SELECT id_repartidor FROM bitacora_movimientos ORDER BY id_bitacora DESC LIMIT 1')[0][0])
        # ASIGNADO solo por asignar/reasignar
        e = self.paq('EN_BODEGA')
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{e}/estatus', {'nuevo_estado': 'ASIGNADO'}, t['adm'])[0], 409)

    def test_revertir_entrega_solo_admin_sin_corte(self):
        t = self.tokens()
        fecha = f'{HOY()} 10:00:00'
        p = self.paq('ENTREGADO', 3, fecha)
        b = {'nuevo_estado': 'EN_RUTA', 'motivo_incidencia': MOTIVO}
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{p}/estatus', b, t['ope'])[0], 403)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{p}/estatus', b, t['rep1'])[0], 403)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{p}/estatus', {'nuevo_estado': 'EN_RUTA'}, t['adm'])[0], 400)
        self.assertEqual(self.estado(p), 'ENTREGADO')
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{p}/estatus', b, t['adm'])[0], 200)
        self.assertEqual(self.db('SELECT estado_paquete, fecha_entrega FROM paquetes WHERE id_paquete=?', (p,))[0][:], ('EN_RUTA', None))
        # con corte ya pagado no se puede revertir
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{p}/estatus', {'nuevo_estado': 'ENTREGADO'}, t['adm'])[0], 200)
        self.assertEqual(self.req('POST', '/api/cortes', {'id_repartidor': 3}, t['adm'])[0], 201)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{p}/estatus', b, t['adm'])[0], 409)
        self.assertEqual(self.estado(p), 'ENTREGADO')

    def test_asignar_y_reasignar_reglas(self):
        t = self.tokens()
        asignar = lambda p, r, tok='ope': self.req('PATCH', f'/api/paquetes/{p}/asignar', {'id_repartidor': r}, t[tok])[0]
        reasignar = lambda p, r, tok='ope': self.req('PATCH', f'/api/paquetes/{p}/reasignar', {'id_repartidor': r}, t[tok])[0]
        for est in ['EN_RUTA', 'ENTREGADO', 'RECHAZADO', 'NO_ENTREGADO', 'DEVUELTO']:
            self.assertEqual(asignar(self.paq(est, 3), 4), 409, est)
        for est in ['ASIGNADO', 'EN_RUTA', 'ENTREGADO', 'DEVUELTO']:
            self.assertEqual(reasignar(self.paq(est, 3), 4), 409, est)
        p = self.paq('EN_BODEGA')
        self.assertEqual(asignar(p, 3), 200)
        self.assertEqual(asignar(p, 4), 200)  # ASIGNADO → otro repartidor
        self.assertEqual(self.db('SELECT reasignado FROM paquetes WHERE id_paquete=?', (p,))[0][0], 0)
        for est, esperado in [('RECHAZADO', 1), ('NO_ENTREGADO', 1), ('EN_BODEGA', 0)]:
            q = self.paq(est, None if est == 'EN_BODEGA' else 3)
            self.assertEqual(reasignar(q, 4), 200, est)
            self.assertEqual(self.db('SELECT reasignado, estado_paquete, id_repartidor FROM paquetes WHERE id_paquete=?', (q,))[0][:], (esperado, 'ASIGNADO', 4))
        self.assertEqual(asignar(self.paq(), 9999), 400)

    def test_rechazo_se_queda_con_el_repartidor_original(self):
        t = self.tokens()
        a3, a4 = self.prelim(t['adm'], 3)['metricas'], self.prelim(t['adm'], 4)['metricas']
        pid = self.req('POST', '/api/paquetes', {'codigo_guia': 'rr1', 'destinatario': 'd', 'direccion_entrega': 'x', 'id_repartidor': 3}, t['ope'])[1]['id_paquete']
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{pid}/rechazar', {'motivo_incidencia': 'Cliente ausente'}, t['ope'])[0], 200)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{pid}/reasignar', {'id_repartidor': 4}, t['ope'])[0], 200)
        d3, d4 = self.prelim(t['adm'], 3)['metricas'], self.prelim(t['adm'], 4)['metricas']
        self.assertEqual(d3['rechazados'], a3['rechazados'] + 1)
        self.assertEqual(d3['asignados'], a3['asignados'] + 1)
        self.assertEqual(d4['rechazados'], a4['rechazados'])
        self.assertEqual(d4['asignados'], a4['asignados'] + 1)  # solo cuenta como asignado activo
        self.assertEqual(self.req('GET', f'/api/paquetes/{pid}/historial', token=t['rep1'])[0], 404)  # ya no es suyo


class TestAsistencia(Fase2):
    def test_asignacion_exige_asistencia(self):
        t = self.tokens()
        b = {'codigo_guia': 'as1', 'destinatario': 'd', 'direccion_entrega': 'x', 'id_repartidor': 5}
        self.assertEqual(self.req('POST', '/api/paquetes', b, t['ope'])[0], 201)  # 5 PRESENTE
        total = None
        for est in ['FALTA', 'JUSTIFICANTE']:
            self.assertEqual(self.req('POST', '/api/asistencia', {'id_usuario': 5, 'estado': est}, t['ope'])[0], 200)
            p = self.paq()
            rb = self.paq('RECHAZADO', 3)
            total = self.db("SELECT COUNT(*) FROM paquetes")[0][0]
            self.assertEqual(self.req('PATCH', f'/api/paquetes/{p}/asignar', {'id_repartidor': 5}, t['ope'])[0], 422, est)
            self.assertEqual(self.req('PATCH', f'/api/paquetes/{rb}/reasignar', {'id_repartidor': 5}, t['ope'])[0], 422)
            self.assertEqual(self.req('POST', '/api/paquetes', {**b, 'codigo_guia': 'as' + est}, t['ope'])[0], 422)
            self.assertEqual(self.req('POST', '/api/paquetes/lote', {'cantidad': 2, 'id_repartidor': 5}, t['ope'])[0], 422)
        self.assertEqual(self.db("SELECT COUNT(*) FROM paquetes")[0][0], total)  # los rechazados por 422 no dejaron nada
        self.assertEqual(self.req('POST', '/api/asistencia', {'id_usuario': 5, 'estado': 'RETARDO'}, t['ope'])[0], 200)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{self.paq()}/asignar', {'id_repartidor': 5}, t['ope'])[0], 200)
        # sin registro hoy (asistencia de ayer no sirve) o inactivo
        nuevo = self.req('POST', '/api/usuarios', {'matricula_empleado': 'R9', 'nombre': 'N', 'apellidos': 'A', 'email': 'r9@x.com',
                                                  'password': 'ClaveLarga1', 'tarifa_paquete': 10}, t['adm'])[1]['id_usuario']
        self.assertEqual(self.req('POST', '/api/asistencia', {'id_usuario': nuevo, 'estado': 'PRESENTE', 'fecha': AYER()}, t['ope'])[0], 200)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{self.paq()}/asignar', {'id_repartidor': nuevo}, t['ope'])[0], 422)
        self.db('UPDATE usuarios SET activo=0 WHERE id_usuario=3')
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{self.paq()}/asignar', {'id_repartidor': 3}, t['ope'])[0], 400)

    def test_validaciones_y_upsert(self):
        t = self.login('operador@bdo.com.mx')
        manana = (date.today() + timedelta(days=1)).isoformat()
        for malo in [{'estado': 'X'}, {'fecha': 'ayer'}, {'fecha': '2025-02-30'}, {'fecha': manana}, {'fecha': 5},
                     {'hora_entrada': '25:00'}, {'hora_entrada': '8:00'}, {'hora_salida': '12:60'}, {'hora_salida': 'x'}]:
            self.assertEqual(self.req('POST', '/api/asistencia', {'id_usuario': 5, **malo}, t)[0], 400, malo)
        self.assertEqual(self.req('GET', '/api/asistencia?fecha=hoy', token=t)[0], 400)
        fila = lambda: self.db('SELECT estado, hora_entrada, hora_salida, observaciones FROM asistencia WHERE id_usuario=5 AND fecha=?', (HOY(),))[0][:]
        self.assertEqual(fila(), ('PRESENTE', '07:45:00', None, 'Asignado a zona Zoquiapan'))
        self.assertEqual(self.req('POST', '/api/asistencia', {'id_usuario': 5, 'hora_salida': '17:30', 'observaciones': 'Cierre'}, t)[0], 200)
        self.assertEqual(fila(), ('PRESENTE', '07:45:00', '17:30:00', 'Cierre'))
        self.assertEqual(self.req('POST', '/api/asistencia', {'id_usuario': 5, 'estado': 'RETARDO'}, t)[0], 200)
        self.assertEqual(fila(), ('RETARDO', '07:45:00', '17:30:00', 'Cierre'))  # no borra lo no enviado
        self.assertEqual(self.req('POST', '/api/asistencia', {'id_usuario': 5, 'hora_entrada': '08:05:09'}, t)[0], 200)
        self.assertEqual(fila()[1], '08:05:09')
        # fecha pasada válida
        self.assertEqual(self.req('POST', '/api/asistencia', {'id_usuario': 5, 'estado': 'FALTA', 'fecha': AYER()}, t)[0], 200)
        self.assertIsNone(self.db('SELECT hora_entrada FROM asistencia WHERE id_usuario=5 AND fecha=?', (AYER(),))[0][0])


class TestAtomicidad(Fase2):
    def test_paquete_y_bitacora_atomicos(self):
        t = self.login('admin@bdo.com.mx')
        antes = self.db('SELECT COUNT(*) FROM paquetes')[0][0], self.db('SELECT COUNT(*) FROM bitacora_movimientos')[0][0]
        with mock.patch.object(server, '_bitacora', side_effect=RuntimeError('boom')):
            self.assertEqual(self.req('POST', '/api/paquetes', {'codigo_guia': 'at1', 'destinatario': 'd', 'direccion_entrega': 'x'}, t)[0], 500)
            self.assertEqual(self.req('PATCH', f'/api/paquetes/{self.paq("EN_RUTA", 3)}/estatus', {'nuevo_estado': 'ENTREGADO'}, t)[0], 500)
        self.assertEqual(self.db('SELECT COUNT(*) FROM paquetes')[0][0], antes[0] + 1)  # solo el paquete auxiliar
        self.assertEqual(self.db("SELECT COUNT(*) FROM paquetes WHERE codigo_guia='at1'")[0][0], 0)
        self.assertEqual(self.db("SELECT estado_paquete FROM paquetes WHERE id_paquete=(SELECT MAX(id_paquete) FROM paquetes)")[0][0], 'EN_RUTA')
        self.assertEqual(self.db('SELECT COUNT(*) FROM bitacora_movimientos')[0][0], antes[1])

    def test_lote_atomico_y_folios_unicos(self):
        t = self.login('admin@bdo.com.mx')
        antes, antes_bit = self.db('SELECT COUNT(*) FROM paquetes')[0][0], self.db('SELECT COUNT(*) FROM bitacora_movimientos')[0][0]
        orig = server._bitacora
        llamadas = []

        def falla_en_la_3(*a):
            llamadas.append(1)
            if len(llamadas) == 3:
                raise RuntimeError('boom')
            return orig(*a)
        with mock.patch.object(server, '_bitacora', side_effect=falla_en_la_3):
            self.assertEqual(self.req('POST', '/api/paquetes/lote', {'cantidad': 5, 'agencia': 'Biker'}, t)[0], 500)
        self.assertEqual(self.db('SELECT COUNT(*) FROM paquetes')[0][0], antes)
        self.assertEqual(self.db('SELECT COUNT(*) FROM bitacora_movimientos')[0][0], antes_bit)
        with mock.patch('time.time', return_value=1700000000.0):
            for _ in range(3):
                self.assertEqual(self.req('POST', '/api/paquetes/lote', {'cantidad': 4, 'agencia': 'BDO'}, t)[0], 201)
        guias = [r[0] for r in self.db("SELECT codigo_guia FROM paquetes WHERE codigo_guia LIKE 'ML-BDO-00000_-%'")]  # mismo segundo → folios 000000, 000001, 000002
        self.assertEqual((len(guias), len(set(guias))), (12, 12))
        self.assertEqual(self.db('SELECT COUNT(*) FROM paquetes')[0][0], antes + 12)


class TestCortes(Fase2):
    def test_preliminar_y_pendientes_comparten_calculo(self):
        t = self.tokens()
        js = self.prelim(t['adm'], 3)
        self.assertEqual((js['tarifa'], js['entregas_pendientes'], js['subtotal_entregas']), (20.0, 2, 40.0))
        self.assertEqual(js['metricas'], {'asignados': 5, 'entregados': 2, 'rechazados': 2, 'no_entregados': 0, 'en_ruta': 1, 'efectividad': 40.0})
        self.assertIsNone(js['corte_existente'])
        s, pend, _ = self.req('GET', '/api/cortes/pendientes', token=t['adm'])
        self.assertEqual(s, 200)
        r3 = [r for r in pend['repartidores'] if r['id_usuario'] == 3][0]
        self.assertEqual(set(r3), {'id_usuario', 'matricula_empleado', 'nombre', 'agencia_asignada', 'activo', 'tarifa', 'entregados_hoy', 'asignados_hoy',
                                   'rechazados_hoy', 'efectividad', 'entregas_pendientes', 'total_pendiente', 'pagado_en_fecha'})
        self.assertEqual((r3['entregados_hoy'], r3['asignados_hoy'], r3['rechazados_hoy'], r3['efectividad'], r3['entregas_pendientes'],
                          r3['total_pendiente'], r3['pagado_en_fecha']), (2, 5, 2, 40.0, 2, 40.0, None))
        self.assertEqual(self.req('POST', '/api/cortes', {'id_repartidor': 3}, t['adm'])[0], 201)
        r3 = [r for r in self.req('GET', '/api/cortes/pendientes', token=t['adm'])[1]['repartidores'] if r['id_usuario'] == 3][0]
        self.assertEqual((r3['entregas_pendientes'], r3['total_pendiente'], r3['pagado_en_fecha']), (0, 0.0, 40.0))
        self.assertEqual(self.prelim(t['adm'], 3)['corte_existente']['total_pagar'], 40.0)
        for tok in ('ope', 'rep1'):
            self.assertEqual(self.req('GET', '/api/cortes/pendientes', token=t[tok])[0], 403)
            self.assertEqual(self.req('POST', '/api/cortes/liquidar-todo', {}, t[tok])[0], 403)

    def test_importes_falsificados_se_ignoran_y_no_se_sobrescribe(self):
        t = self.login('admin@bdo.com.mx')
        falso = {'id_repartidor': 3, 'total_entregados': 999, 'total_asignados': 5, 'tarifa_aplicada': 500, 'subtotal_entregas': 1,
                 'total_pagar': 99999, 'estado_pago': 'PENDIENTE', 'id_administrador': 4}
        s, js, _ = self.req('POST', '/api/cortes', falso, t)
        self.assertEqual((s, js['total_pagar']), (201, 40.0))
        c = self.db('SELECT total_entregados, tarifa_aplicada, subtotal_entregas, total_pagar, estado_pago, id_administrador FROM cortes_caja')[0][:]
        self.assertEqual(c, (2, 20.0, 40.0, 40.0, 'PAGADO', 1))
        self.assertEqual(self.db('SELECT COUNT(*) FROM paquetes WHERE id_corte IS NOT NULL')[0][0], 2)
        s, js, _ = self.req('POST', '/api/cortes', {'id_repartidor': 3, 'bono_adicional': 500, 'observaciones': 'x' * 10}, t)
        self.assertEqual(s, 409)
        self.assertEqual(self.db('SELECT COUNT(*), SUM(total_pagar) FROM cortes_caja')[0][:], (1, 40.0))

    def test_no_se_paga_dos_veces_y_entrega_tardia(self):
        t = self.tokens()
        self.db("UPDATE paquetes SET fecha_entrega=? WHERE id_repartidor=3 AND estado_paquete='ENTREGADO'", (f'{AYER()} 10:00:00',))
        s, js, _ = self.req('POST', '/api/cortes', {'id_repartidor': 3, 'fecha_corte': AYER()}, t['adm'])
        self.assertEqual((s, js['corte']['total_entregados'], js['total_pagar']), (201, 2, 40.0))
        self.assertEqual(self.req('POST', '/api/cortes', {'id_repartidor': 3, 'fecha_corte': AYER()}, t['adm'])[0], 409)
        # hoy no hay nada pendiente: no se vuelve a pagar lo de ayer
        self.assertEqual(self.req('POST', '/api/cortes', {'id_repartidor': 3}, t['adm'])[0], 409)
        # entrega de hoy + una entrega tardía de hace 3 días que nunca se pagó
        en_ruta = self.db("SELECT id_paquete FROM paquetes WHERE id_repartidor=3 AND estado_paquete='EN_RUTA'")[0][0]
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{en_ruta}/estatus', {'nuevo_estado': 'ENTREGADO'}, t['adm'])[0], 200)
        self.paq('ENTREGADO', 3, f'{(date.today() - timedelta(days=3)).isoformat()} 09:00:00')
        s, js, _ = self.req('POST', '/api/cortes', {'id_repartidor': 3}, t['adm'])
        self.assertEqual((s, js['corte']['total_entregados'], js['total_pagar']), (201, 2, 40.0))
        self.assertEqual(self.req('POST', '/api/cortes', {'id_repartidor': 3}, t['adm'])[0], 409)
        self.assertEqual(self.db("SELECT COUNT(*) FROM paquetes WHERE estado_paquete='ENTREGADO' AND id_repartidor=3 AND id_corte IS NULL")[0][0], 0)

    def test_validaciones_bono_descuento(self):
        t = self.login('admin@bdo.com.mx')
        post = lambda **k: self.req('POST', '/api/cortes', {'id_repartidor': 3, **k}, t)
        manana = (date.today() + timedelta(days=1)).isoformat()
        for malo in [{'bono_adicional': -1}, {'descuentos': -0.01}, {'bono_adicional': 'x'}, {'descuentos': True}, {'bono_adicional': 5},
                     {'descuentos': 5}, {'descuentos': 40.01, 'observaciones': 'exceso'}, {'bono_adicional': 5, 'descuentos': 45.01, 'observaciones': 'exceso'},
                     {'fecha_corte': manana}, {'fecha_corte': '2025-13-01'}, {'fecha_corte': 'x'}, {'fecha_corte': 20250101}]:
            self.assertEqual(post(**malo)[0], 400, malo)
        for crudo in (b'{"id_repartidor": 3, "bono_adicional": NaN}', b'{"id_repartidor": 3, "descuentos": Infinity}'):
            self.assertEqual(self.req('POST', '/api/cortes', raw=crudo, token=t)[0], 400)
        self.assertEqual(self.req('POST', '/api/cortes', {'id_repartidor': 9999}, t)[0], 404)
        self.assertEqual(self.req('POST', '/api/cortes', {'id_repartidor': 5}, t)[0], 409)  # nada pendiente
        self.assertEqual(self.db('SELECT COUNT(*) FROM cortes_caja')[0][0], 0)
        s, js, _ = post(bono_adicional=10.126, descuentos=50.126, observaciones='ajuste')  # descuento = subtotal + bono
        self.assertEqual((s, js['total_pagar'], js['corte']['bono_adicional'], js['corte']['descuentos']), (201, 0.0, 10.13, 50.13))

    def test_tarifa_cero_e_inactivo_con_pendiente(self):
        t = self.login('admin@bdo.com.mx')
        self.db('UPDATE usuarios SET tarifa_paquete=0 WHERE id_usuario=3')
        s, js, _ = self.req('POST', '/api/cortes', {'id_repartidor': 3}, t)
        self.assertEqual((s, js['corte']['tarifa_aplicada'], js['total_pagar']), (201, 0.0, 0.0))
        self.assertEqual(self.db('SELECT tarifa_aplicada FROM cortes_caja')[0][0], 0.0)
        self.db('UPDATE usuarios SET activo=0 WHERE id_usuario=5')
        ids = lambda: [r['id_usuario'] for r in self.req('GET', '/api/cortes/pendientes', token=t)[1]['repartidores']]
        self.assertNotIn(5, ids())  # inactivo sin pendientes no aparece
        self.paq('ENTREGADO', 5, f'{HOY()} 11:00:00')
        self.assertIn(5, ids())
        s, js, _ = self.req('POST', '/api/cortes', {'id_repartidor': 5}, t)
        self.assertEqual((s, js['total_pagar']), (201, 18.0))

    def test_liquidar_todo(self):
        t = self.login('admin@bdo.com.mx')
        self.assertEqual(self.req('POST', '/api/cortes', {'id_repartidor': 4}, t)[0], 201)
        self.paq('ENTREGADO', 4, f'{HOY()} 12:00:00')  # pendiente, pero el corte de hoy ya existe
        s, js, _ = self.req('POST', '/api/cortes/liquidar-todo', {}, t)
        self.assertEqual((s, js['cantidad'], js['total']), (200, 1, 40.0))
        self.assertEqual([o['id_usuario'] for o in js['omitidos']], [4])
        self.assertEqual(self.db('SELECT COUNT(*) FROM cortes_caja')[0][0], 2)
        self.assertEqual(self.req('POST', '/api/cortes/liquidar-todo', {'fecha': 'x'}, t)[0], 400)
        s, js, _ = self.req('POST', '/api/cortes/liquidar-todo', {}, t)
        self.assertEqual((s, js['cantidad'], js['total']), (200, 0, 0.0))

    def test_liquidar_todo_es_atomico(self):
        t = self.login('admin@bdo.com.mx')
        orig, n = server.crear_corte, []

        def falla_en_la_2(*a):
            n.append(1)
            if len(n) == 2:
                raise RuntimeError('boom')
            return orig(*a)
        with mock.patch.object(server, 'crear_corte', side_effect=falla_en_la_2):
            self.assertEqual(self.req('POST', '/api/cortes/liquidar-todo', {}, t)[0], 500)
        self.assertEqual(n, [1, 1])
        self.assertEqual(self.db('SELECT COUNT(*) FROM cortes_caja')[0][0], 0)
        self.assertEqual(self.db('SELECT COUNT(*) FROM paquetes WHERE id_corte IS NOT NULL')[0][0], 0)

    def test_dos_cortes_concurrentes_solo_uno_gana(self):
        t = self.login('admin@bdo.com.mx')
        res, barrera = [], threading.Barrier(2)

        def pagar():
            barrera.wait()
            res.append(self.req('POST', '/api/cortes', {'id_repartidor': 3}, t)[0])
        hilos = [threading.Thread(target=pagar) for _ in range(2)]
        [h.start() for h in hilos]
        [h.join() for h in hilos]
        self.assertEqual(sorted(res), [201, 409])
        self.assertEqual(self.db('SELECT COUNT(*), SUM(total_pagar) FROM cortes_caja')[0][:], (1, 40.0))

    def test_fechas_mal_formadas(self):
        t = self.login('admin@bdo.com.mx')
        for q in ['/api/cortes/calcular-preliminar?id_repartidor=3&fecha=x', '/api/cortes/calcular-preliminar?id_repartidor=3&fecha=2025-02-30',
                  '/api/cortes/calcular-preliminar?id_repartidor=3&fecha=2999-01-01', '/api/cortes/pendientes?fecha=hoy',
                  '/api/nomina/semanal?id_repartidor=3&fecha=31/12/2025', '/api/asistencia?fecha=x']:
            self.assertEqual(self.req('GET', q, token=t)[0], 400, q)
        self.assertEqual(self.req('GET', '/api/cortes/calcular-preliminar?id_repartidor=3', token=t)[0], 200)


class TestNomina(Fase2):
    def semana(self, tok, q='id_repartidor=3&fecha=2025-10-02'):
        s, js, _ = self.req('GET', f'/api/nomina/semanal?{q}', token=tok)
        self.assertEqual(s, 200, js)
        return js

    def preparar(self):
        # Semana lun 2025-09-29 → dom 2025-10-05 (cruza de mes). Rep 3 tiene tarifa vigente 20.
        self.db("""INSERT INTO cortes_caja (id_corte, id_repartidor, fecha_corte, total_entregados, tarifa_aplicada, subtotal_entregas,
                   bono_adicional, descuentos, total_pagar, id_administrador) VALUES (900, 3, '2025-09-29', 2, 15, 30, 5, 2, 33, 1)""")
        for _ in range(2):
            self.paq('ENTREGADO', 3, '2025-09-29 10:00:00', 900)
        self.paq('ENTREGADO', 3, '2025-10-01 11:00:00')
        r = self.paq('RECHAZADO', 3)
        self.db("""INSERT INTO bitacora_movimientos (id_paquete, estado_anterior, estado_nuevo, id_usuario, motivo, fecha_movimiento, id_repartidor)
                   VALUES (?, 'EN_RUTA', 'RECHAZADO', 1, 'Cliente ausente', '2025-09-30 10:00:00', 3)""", (r,))

    def test_semana_que_cruza_de_mes(self):
        t = self.tokens()
        self.preparar()
        js = self.semana(t['adm'])
        self.assertEqual((js['semana_inicio'], js['semana_fin'], js['repartidor']['id_usuario']), ('2025-09-29', '2025-10-04', 3))
        self.assertEqual([d['dia'] for d in js['dias']], ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado'])
        self.assertEqual([d['fecha'] for d in js['dias']][:3], ['2025-09-29', '2025-09-30', '2025-10-01'])
        lun, mar, mie = js['dias'][:3]
        self.assertEqual((lun['asignados'], lun['entregados'], lun['rechazados'], lun['efectividad'], lun['tarifa'], lun['paga'], lun['estado']),
                         (2, 2, 0, 100.0, 15.0, 30.0, 'LIQUIDADO'))
        self.assertEqual((mar['asignados'], mar['entregados'], mar['rechazados'], mar['efectividad'], mar['paga'], mar['estado']),
                         (1, 0, 1, 0.0, 0.0, 'SIN_ENTREGAS'))
        self.assertEqual((mie['entregados'], mie['tarifa'], mie['paga'], mie['estado']), (1, 20.0, 20.0, 'POR_LIQUIDAR'))
        self.assertEqual(js['totales'], {'asignados': 4, 'entregados': 3, 'rechazados': 1, 'efectividad': 75.0, 'paga': 50.0, 'liquidado': 30.0,
                                         'pendiente': 20.0, 'bonos': 5.0, 'descuentos': 2.0, 'neto': 53.0})
        self.assertEqual(js['hoy'], {'entregados': 2, 'paga': 40.0})
        # domingo solo con actividad
        self.paq('ENTREGADO', 3, '2025-10-05 08:00:00')
        js = self.semana(t['adm'], 'id_repartidor=3&fecha=2025-09-29')
        self.assertEqual((js['dias'][-1]['dia'], js['dias'][-1]['estado'], js['semana_fin']), ('Domingo', 'POR_LIQUIDAR', '2025-10-05'))

    def test_roles_y_futuro(self):
        t = self.tokens()
        self.preparar()
        self.assertEqual(self.req('GET', '/api/nomina/semanal?id_repartidor=3', token=t['ope'])[0], 403)
        self.assertEqual(self.req('GET', '/api/nomina/semanal', token=t['adm'])[0], 400)
        self.assertEqual(self.req('GET', '/api/nomina/semanal?id_repartidor=1', token=t['adm'])[0], 404)
        # el repartidor siempre ve la suya, aunque pida otra
        self.assertEqual(self.semana(t['rep1'], 'id_repartidor=4&fecha=2025-10-02')['repartidor']['id_usuario'], 3)
        self.assertEqual(self.semana(t['rep2'], 'id_repartidor=3&fecha=2025-10-02')['repartidor']['id_usuario'], 4)
        js = self.semana(t['adm'], f'id_repartidor=3&fecha={HOY()}')
        self.assertTrue(all(d['estado'] == 'FUTURO' for d in js['dias'] if d['fecha'] > HOY()))
        self.assertTrue(all(d['estado'] != 'FUTURO' for d in js['dias'] if d['fecha'] <= HOY()))
        futuro = self.semana(t['adm'], f'id_repartidor=3&fecha={(date.today() + timedelta(days=30)).isoformat()}')
        self.assertTrue(all(d['estado'] == 'FUTURO' for d in futuro['dias']) and futuro['totales']['paga'] == 0)

    def test_dashboard(self):
        t = self.tokens()
        js = self.req('GET', '/api/dashboard/metricas', token=t['adm'])[1]
        r = {x['id_usuario']: x for x in js['rendimiento']}
        self.assertEqual((r[3]['entregados'], r[3]['total_asignados'], r[3]['efectividad_porcentaje'], r[3]['cobro_estimado_hoy']), (2, 5, 40.0, 40.0))
        self.assertEqual((r[5]['efectividad_porcentaje'], r[5]['cobro_estimado_hoy']), (0.0, 0.0))  # sin datos = 0
        meses = [m['mes'] for m in js['mensual']]
        self.assertEqual(len(meses), 6)
        self.assertEqual(meses, sorted(set(meses)))
        self.assertEqual(meses[-1], HOY()[:7])
        self.assertEqual(js['mensual'][-1]['entregados'], 3)
        self.assertEqual(js['finanzas'], {'nomina_liquidada_mes': 0.0, 'pendiente_total': 58.0, 'tarifa_promedio': round((20 + 18 + 18) / 3, 2)})
        self.assertEqual(self.req('POST', '/api/cortes', {'id_repartidor': 3}, t['adm'])[0], 201)
        js = self.req('GET', '/api/dashboard/metricas', token=t['adm'])[1]
        self.assertEqual((js['mensual'][-1]['comisiones'], js['finanzas']['nomina_liquidada_mes'], js['finanzas']['pendiente_total']), (40.0, 40.0, 18.0))

    def test_historial_sin_datos_de_nomina(self):
        t = self.tokens()
        self.assertEqual(self.req('POST', '/api/cortes', {'id_repartidor': 3}, t['adm'])[0], 201)
        pid = self.db("SELECT id_paquete FROM paquetes WHERE estado_paquete='ENTREGADO' AND id_repartidor=3")[0][0]
        for tok in ('rep1', 'adm'):
            s, js, _ = self.req('GET', f'/api/paquetes/{pid}/historial', token=t[tok])
            self.assertEqual(s, 200)
            txt = json.dumps(js)
            for prohibido in ('id_corte', 'tarifa', 'total_pagar', 'bono'):
                self.assertNotIn(prohibido, txt)
        s, js, _ = self.req('GET', '/api/paquetes', token=t['rep1'])
        self.assertTrue(js['paquetes'] and all('id_corte' not in p for p in js['paquetes']))


class TestUsuariosAdmin(Fase2):
    def test_put_usuario(self):
        t = self.tokens()
        put = lambda i, b, tok='adm': self.req('PUT', f'/api/usuarios/{i}', b, t[tok])
        s, js, _ = put(3, {'telefono': '5599', 'tarifa_paquete': 25.456, 'agencia_asignada': 'Biker', 'ignorado': 1, 'id_rol': 1})
        self.assertEqual(s, 200, js)
        self.assertNotIn('password_hash', json.dumps(js))
        self.assertEqual(self.db('SELECT telefono, tarifa_paquete, agencia_asignada, id_rol, nombre FROM usuarios WHERE id_usuario=3')[0][:],
                         ('5599', 25.46, 'Biker', 3, 'Alejandro'))  # parcial: lo demás intacto, el rol no cambia
        self.assertEqual(put(3, {'nombre': 'Ale', 'apellidos': 'T', 'email': 'NUEVO@x.com'})[0], 200)
        self.assertEqual(self.db('SELECT email FROM usuarios WHERE id_usuario=3')[0][0], 'nuevo@x.com')
        for malo in [{}, {'x': 1}, {'tarifa_paquete': 0}, {'tarifa_paquete': 1001}, {'tarifa_paquete': 'x'}, {'agencia_asignada': 'Otra'},
                     {'nombre': ' '}, {'nombre': 5}, {'email': 'sin-arroba'}]:
            self.assertEqual(put(3, malo)[0], 400, malo)
        self.assertEqual(put(3, {'email': 'operador@bdo.com.mx'})[0], 409)
        self.assertEqual(put(999, {'nombre': 'x'})[0], 404)
        self.assertEqual(put(3, {'nombre': 'x'}, 'ope')[0], 403)
        self.assertEqual(put(3, {'nombre': 'x'}, 'rep1')[0], 403)
        self.assertEqual(self.req('PUT', '/api/usuarios/3', {'nombre': 'x'})[0], 401)
        self.assertNotIn('password_hash', json.dumps(self.req('GET', '/api/usuarios', token=t['adm'])[1]))

    def test_estado_usuario(self):
        t = self.tokens()
        estado = lambda i, b, tok='adm': self.req('PATCH', f'/api/usuarios/{i}/estado', b, t[tok])
        self.assertEqual(estado(1, {'activo': False})[0], 403)  # a sí mismo
        self.assertEqual(estado(3, {'activo': False})[0], 409)  # tiene paquetes en ruta
        self.assertEqual(estado(5, {'activo': 'false'})[0], 400)
        self.assertEqual(estado(5, {})[0], 400)
        self.assertEqual(estado(999, {'activo': True})[0], 404)
        self.assertEqual(estado(5, {'activo': False}, 'ope')[0], 403)
        tok5 = self.login('repartidor3@bdo.com.mx')
        self.assertEqual(estado(5, {'activo': False})[0], 200)
        self.assertEqual(self.req('GET', '/api/auth/perfil', token=tok5)[0], 401)
        self.assertEqual(self.req('POST', '/api/auth/login', {'identificador': 'repartidor3@bdo.com.mx', 'password': PWD})[0], 403)
        self.assertEqual(estado(5, {'activo': True})[0], 200)
        self.login('repartidor3@bdo.com.mx')
        self.assertEqual(estado(2, {'activo': False})[0], 200)  # un operador sí se puede desactivar
        self.assertEqual(self.req('GET', '/api/auth/perfil', token=t['ope'])[0], 401)

    def test_restablecer_password(self):
        t = self.tokens()
        rp = lambda i, b, tok='adm': self.req('POST', f'/api/usuarios/{i}/restablecer-password', b, t[tok])
        tok5 = self.login('repartidor3@bdo.com.mx')
        self.assertEqual(rp(1, {'password': 'OtraClave123'})[0], 403)
        self.assertEqual(rp(5, {'password': 'corta'})[0], 400)
        self.assertEqual(rp(5, {})[0], 400)
        self.assertEqual(rp(999, {'password': 'OtraClave123'})[0], 404)
        self.assertEqual(rp(5, {'password': 'OtraClave123'}, 'ope')[0], 403)
        s, js, _ = rp(5, {'password': 'OtraClave123'})
        self.assertEqual(s, 200)
        self.assertNotIn('OtraClave123', json.dumps(js))
        self.assertEqual(self.db('SELECT debe_cambiar_password FROM usuarios WHERE id_usuario=5')[0][0], 1)
        self.assertEqual(self.req('GET', '/api/auth/perfil', token=tok5)[0], 401)  # sesiones cerradas
        self.assertEqual(self.req('POST', '/api/auth/login', {'identificador': 'repartidor3@bdo.com.mx', 'password': PWD})[0], 401)
        nuevo = self.login('repartidor3@bdo.com.mx', 'OtraClave123')
        self.assertEqual(self.req('GET', '/api/paquetes', token=nuevo)[1]['codigo'], 'CAMBIAR_PASSWORD')

    def test_cambiar_password_usa_throttle(self):
        t = self.login('repartidor1@bdo.com.mx')
        cp = lambda a: self.req('POST', '/api/auth/cambiar-password', {'password_actual': a, 'password_nueva': 'NuevaClave123'}, t)[0]
        for _ in range(5):
            self.assertEqual(cp('mala'), 400)
        self.assertEqual(cp(PWD), 429)  # bloqueado aun con la contraseña correcta
        self.assertEqual(self.db('SELECT debe_cambiar_password FROM usuarios WHERE id_usuario=3')[0][0], 0)
        server._fallos.clear()
        self.assertEqual(cp(PWD), 200)


class TestMigracionLegada(Base):
    def test_esquema_original_y_backfill_de_cortes(self):
        p = os.path.join(self.tmp.name, 'original.db')
        c = sqlite3.connect(p)
        c.executescript("""
        CREATE TABLE roles (id_rol INTEGER PRIMARY KEY AUTOINCREMENT, nombre_rol TEXT UNIQUE NOT NULL, descripcion TEXT);
        CREATE TABLE usuarios (id_usuario INTEGER PRIMARY KEY AUTOINCREMENT, matricula_empleado TEXT UNIQUE NOT NULL, nombre TEXT NOT NULL,
            apellidos TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, telefono TEXT, id_rol INTEGER NOT NULL,
            tarifa_paquete REAL NOT NULL DEFAULT 18.00, activo INTEGER DEFAULT 1, created_at TEXT, agencia_asignada TEXT DEFAULT 'BDO');
        CREATE TABLE asistencia (id_asistencia INTEGER PRIMARY KEY AUTOINCREMENT, id_usuario INTEGER NOT NULL, fecha TEXT NOT NULL,
            hora_entrada TEXT, hora_salida TEXT, estado TEXT NOT NULL DEFAULT 'PRESENTE', observaciones TEXT, created_at TEXT, UNIQUE(id_usuario, fecha));
        CREATE TABLE paquetes (id_paquete INTEGER PRIMARY KEY AUTOINCREMENT, codigo_guia TEXT UNIQUE NOT NULL, remitente TEXT,
            destinatario TEXT NOT NULL, direccion_entrega TEXT NOT NULL, codigo_postal TEXT NOT NULL, zona TEXT NOT NULL, id_repartidor INTEGER,
            estado_paquete TEXT NOT NULL DEFAULT 'EN_BODEGA', motivo_incidencia TEXT, fecha_ingreso TEXT, fecha_entrega TEXT);
        CREATE TABLE bitacora_movimientos (id_bitacora INTEGER PRIMARY KEY AUTOINCREMENT, id_paquete INTEGER NOT NULL, estado_anterior TEXT,
            estado_nuevo TEXT NOT NULL, id_usuario INTEGER NOT NULL, motivo TEXT, fecha_movimiento TEXT);
        CREATE TABLE cortes_caja (id_corte INTEGER PRIMARY KEY AUTOINCREMENT, id_repartidor INTEGER NOT NULL, fecha_corte TEXT NOT NULL,
            total_asignados INTEGER NOT NULL DEFAULT 0, total_entregados INTEGER NOT NULL DEFAULT 0, total_rechazados INTEGER NOT NULL DEFAULT 0,
            total_no_entregados INTEGER NOT NULL DEFAULT 0, tarifa_aplicada REAL NOT NULL DEFAULT 18.00, subtotal_entregas REAL NOT NULL DEFAULT 0,
            bono_adicional REAL NOT NULL DEFAULT 0, descuentos REAL NOT NULL DEFAULT 0, total_pagar REAL NOT NULL DEFAULT 0,
            estado_pago TEXT NOT NULL DEFAULT 'PAGADO', observaciones TEXT, id_administrador INTEGER NOT NULL, created_at TEXT,
            UNIQUE(id_repartidor, fecha_corte));
        INSERT INTO roles VALUES (1, 'ADMINISTRADOR', ''), (3, 'REPARTIDOR', '');
        INSERT INTO usuarios (matricula_empleado, nombre, apellidos, email, password_hash, id_rol, tarifa_paquete) VALUES
            ('A', 'a', 'a', 'a@x', 'h', 1, 0), ('R1', 'r', 'r', 'r1@x', 'h', 3, 20), ('R2', 'r', 'r', 'r2@x', 'h', 3, 20);
        INSERT INTO paquetes (codigo_guia, destinatario, direccion_entrega, codigo_postal, zona, id_repartidor, estado_paquete, fecha_entrega) VALUES
            ('p1', 'd', 'x', '1', 'z', 2, 'ENTREGADO', '2025-01-10 10:00:00'),
            ('p2', 'd', 'x', '1', 'z', 2, 'ENTREGADO', '2025-01-11 10:00:00'),
            ('p3', 'd', 'x', '1', 'z', 3, 'ENTREGADO', '2025-01-10 10:00:00'),
            ('p4', 'd', 'x', '1', 'z', 3, 'EN_RUTA', NULL);
        INSERT INTO bitacora_movimientos (id_paquete, estado_anterior, estado_nuevo, id_usuario) VALUES (1, 'EN_RUTA', 'ENTREGADO', 1);
        INSERT INTO cortes_caja (id_repartidor, fecha_corte, estado_pago, id_administrador) VALUES (2, '2025-01-10', 'PAGADO', 1), (3, '2025-01-10', 'PENDIENTE', 1);
        """)
        c.commit(); c.close()
        server.DB_FILE = p
        server.init_database()
        corte = lambda g: self.db('SELECT id_corte FROM paquetes WHERE codigo_guia=?', (g,))[0][0]
        self.assertEqual([corte('p1'), corte('p2'), corte('p3'), corte('p4')], [1, None, None, None])  # mismo repartidor Y misma fecha, solo PAGADO
        self.assertEqual(self.db('SELECT id_repartidor FROM bitacora_movimientos')[0][0], 2)
        cols = {r[1]: r for r in self.db('PRAGMA table_info(bitacora_movimientos)')}
        self.assertEqual(cols['id_repartidor'][3], 0)  # nullable
        # el backfill ocurre una sola vez: un corte posterior no se aplica por arranque
        self.db("INSERT INTO cortes_caja (id_repartidor, fecha_corte, estado_pago, id_administrador) VALUES (2, '2025-01-11', 'PAGADO', 1)")
        antes = self.db('SELECT codigo_guia, id_corte FROM paquetes ORDER BY 1')
        server.init_database()
        self.assertEqual(antes, self.db('SELECT codigo_guia, id_corte FROM paquetes ORDER BY 1'))
        self.assertIsNone(corte('p2'))
        # el servidor sobre la base migrada funciona de punta a punta
        self.db("UPDATE usuarios SET password_hash=?, debe_cambiar_password=0 WHERE id_usuario=1", (server.hash_password(PWD),))
        h = self.login('a@x')
        self.assertEqual(self.req('GET', '/api/cortes/pendientes?fecha=2025-02-01', token=h)[0], 200)



# ---------------------------------------------------------------------------
# Fase 4A: pruebas adversariales
# ---------------------------------------------------------------------------
PERMISO = 'No tiene permisos para esta operación'


def _muestra(rx):
    return rx.pattern.replace('[^/]+', '1').replace('[0-9]{1,10}', '1')


class TestRBAC(Fase2):
    def test_tabla_rutas_por_rol(self):
        t = self.tokens()
        correos = {1: 'admin@bdo.com.mx', 2: 'operador@bdo.com.mx', 3: 'repartidor1@bdo.com.mx'}
        for m, rx, roles in server.RUTAS:
            p = _muestra(rx)
            self.assertEqual(self.req(m, p, {} if m != 'GET' else None)[0], 401, (m, p))
            for id_rol, tok in ((1, t['adm']), (2, t['ope']), (3, t['rep1'])):
                if p == '/api/auth/logout':
                    tok = self.login(correos[id_rol])
                s, js, _ = self.req(m, p, {} if m != 'GET' else None, tok)
                self.assertLess(s, 500, (id_rol, m, p, js))
                denegado = s == 403 and js and js.get('mensaje') == PERMISO
                self.assertEqual(bool(denegado), id_rol not in roles, (id_rol, m, p, s, js))

    def test_metodos_no_registrados_nunca_ejecutan(self):
        t = self.login('admin@bdo.com.mx')
        registrados = {(m, _muestra(rx)) for m, rx, _ in server.RUTAS} | {('GET', '/api/health'), ('POST', '/api/auth/login')}
        antes = [tuple(r) for r in self.db('SELECT id_paquete, estado_paquete, id_repartidor FROM paquetes')]
        for p in {p for _, p in registrados}:
            for m in ('GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS'):
                if (m, p) in registrados:
                    continue
                s, js, _ = self.req(m, p, {} if m in ('POST', 'PUT', 'PATCH') else None, t)
                self.assertIn(s, (404, 405, 501), (m, p, s))
        self.assertEqual(antes, [tuple(r) for r in self.db('SELECT id_paquete, estado_paquete, id_repartidor FROM paquetes')])

    def test_trucos_de_ruta_no_saltan_el_rol(self):
        t = self.tokens()
        trucos = ['/api/usuarios/', '/api//usuarios', '/api/./usuarios', '/api/paquetes/../usuarios', '/API/usuarios', '//api/usuarios',
                  '/api/usuarios%2F', '/api/%75suarios', '/api/usuarios;x=1', '/api/usuarios/%2e%2e/cortes', '/api/cortes/',
                  '/api/dashboard/metricas/', '/api/usuarios?x=/api/health', '/api/usuarios%3Fx', '/api/usuarios%00',
                  '/api/usuarios/1%2Festado', '/api/usuarios/1/estado/', '/api/paquetes/1%2Fasignar']
        for p in trucos:
            for tok in (t['rep1'], t['ope']):
                for m in ('GET', 'POST', 'PATCH', 'PUT', 'HEAD'):
                    s, js, _ = self.req(m, p, {} if m in ('POST', 'PATCH', 'PUT') else None, tok)
                    self.assertTrue(s >= 400 and not (js or {}).get('usuarios') and not (js or {}).get('cortes'), (m, p, s))
        # una barra codificada dentro del id no cambia la ruta ni el rol
        self.assertEqual(self.req('PATCH', '/api/paquetes/1%2Fasignar/estatus', {'nuevo_estado': 'EN_RUTA'}, t['adm'])[0], 404)

    def test_query_duplicada_no_salta_el_filtro_forzado(self):
        t = self.tokens()
        s, js, _ = self.req('GET', '/api/paquetes?id_repartidor=4&id_repartidor=3&id_repartidor=4', token=t['rep1'])
        self.assertTrue(js['paquetes'] and {p['id_repartidor'] for p in js['paquetes']} == {3})
        for q in ('id_repartidor=4&id_repartidor=3', 'id_repartidor=3&id_repartidor=4', 'ID_REPARTIDOR=4', 'id_repartidor[]=4'):
            s, js, _ = self.req('GET', f'/api/cortes/calcular-preliminar?{q}', token=t['rep1'])
            self.assertEqual((s, js['repartidor']['id_usuario']), (200, 3), q)
            s, js, _ = self.req('GET', f'/api/nomina/semanal?{q}', token=t['rep1'])
            self.assertEqual((s, js['repartidor']['id_usuario']), (200, 3), q)

    def test_estaticos_no_salen_del_frontend(self):
        for p in ('/../server.py', '/%2e%2e/server.py', '/..%5cserver.py', '/%2e%2e%2fserver.py', '/..%2f..%2flogistica.db', '/frontend/../server.py', '/server.py'):
            self.assertNotEqual(self.req('GET', p)[0], 200, p)


class TestGuias(Fase2):
    def alta(self, tok, guia, **extra):
        return self.req('POST', '/api/paquetes', {'codigo_guia': guia, 'destinatario': 'd', 'direccion_entrega': 'x', **extra}, tok)

    def test_alta_individual_solo_guias_aptas_para_url(self):
        t = self.login('admin@bdo.com.mx')
        n = self.db('SELECT COUNT(*) FROM paquetes')[0][0]
        for malo in ['A/B', 'A B', 'A%20B', 'ÁÑO-1', 'A?B', 'a#b', '../x', 'A\x00B', 'A\nB', 'X' * 65, '-ABC', '\\x', 'A;B', 'ñ']:
            self.assertEqual(self.alta(t, malo)[0], 400, repr(malo))
        self.assertEqual(self.db('SELECT COUNT(*) FROM paquetes')[0][0], n)
        s, js, _ = self.alta(t, 'ml-9.8_x-1')
        self.assertEqual((s, js['guia']), (201, 'ML-9.8_X-1'))
        for g in ('ML-9.8_X-1', 'ml-9.8_x-1'):  # la consulta por guía tolera minúsculas
            self.assertEqual(self.req('GET', f'/api/paquetes/{g}/historial', token=t)[0], 200, g)
        self.assertEqual(self.alta(t, 'X' * 64)[0], 201)

    def test_guias_raras_ya_guardadas_son_alcanzables_codificadas(self):
        t = self.login('admin@bdo.com.mx')
        for g in ['A/B', 'con espacio', '50%', 'ñandú-ü', 'a?b#c', 'x\\y']:
            pid = self.paq()
            self.db('UPDATE paquetes SET codigo_guia=? WHERE id_paquete=?', (g, pid))
            s, js, _ = self.req('GET', '/api/paquetes/' + urllib.parse.quote(g, safe='') + '/historial', token=t)
            self.assertEqual((s, js and js['paquete']['id_paquete']), (200, pid), g)

    def test_guia_numerica_igual_a_otro_id_no_se_confunde(self):
        t = self.tokens()
        a, b = self.paq('EN_RUTA', 3), self.paq('EN_RUTA', 3)
        self.db('UPDATE paquetes SET codigo_guia=? WHERE id_paquete=?', (str(a), b))  # la guía de B es el id de A
        s, js, _ = self.req('GET', f'/api/paquetes/{a}/historial', token=t['adm'])
        self.assertEqual(js['paquete']['id_paquete'], a)  # determinista: solo dígitos = id si existe
        s, js, _ = self.req('GET', f'/api/paquetes/{a}/historial?por=guia', token=t['adm'])
        self.assertEqual(js['paquete']['id_paquete'], b)
        # las acciones caen sobre el mismo paquete que se consulta
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{a}/estatus?por=guia', {'nuevo_estado': 'ENTREGADO'}, t['adm'])[0], 200)
        self.assertEqual((self.estado(a), self.estado(b)), ('EN_RUTA', 'ENTREGADO'))
        # formas no canónicas nunca se leen como id
        for raro in ('1e0', '%2B1', '01', '1.0', '%201', '0x1'):
            self.assertEqual(self.req('GET', f'/api/paquetes/{raro}/historial', token=t['adm'])[0], 404, raro)
        # una guía ML real (11 dígitos) sigue funcionando
        s, js, _ = self.req('GET', '/api/paquetes/47785072515/historial', token=t['adm'])
        self.assertEqual(js['paquete']['codigo_guia'], '47785072515')

    def test_repartidor_no_alcanza_paquete_ajeno_por_colision(self):
        t = self.tokens()
        propio, ajeno = self.paq('EN_RUTA', 3), self.paq('EN_RUTA', 4)
        self.db('UPDATE paquetes SET codigo_guia=? WHERE id_paquete=?', (str(ajeno), propio))
        # "ajeno" como id es de rep2: rep1 recibe 404, nunca el propio por accidente
        self.assertEqual(self.req('GET', f'/api/paquetes/{ajeno}/historial', token=t['rep1'])[0], 404)
        self.assertEqual(self.req('GET', f'/api/paquetes/{ajeno}/historial?por=guia', token=t['rep1'])[1]['paquete']['id_paquete'], propio)


class TestNumericos(Fase2):
    def test_valores_numericos_hostiles_dan_4xx(self):
        t = self.login('admin@bdo.com.mx')
        tablas = ('paquetes', 'cortes_caja', 'usuarios', 'asistencia', 'bitacora_movimientos')
        cuentas = lambda: [self.db(f'SELECT COUNT(*) FROM {x}')[0][0] for x in tablas]
        base = cuentas()
        malos = ['true', 'false', '"NaN"', 'NaN', 'Infinity', '-Infinity', '1e400', '-1e400', '1e30', '99999999999999999999999', '[]', '{}', '"abc"', '1.5', '-1', '[3]']
        nuevo = '{"matricula_empleado": "N1", "nombre": "n", "email": "n@x.mx", "password": "Abcdef123", "id_rol": 3, "tarifa_paquete": %s}'
        casos = [('/api/cortes', 'POST', '{"id_repartidor": %s}'),
                 ('/api/cortes', 'POST', '{"id_repartidor": 3, "bono_adicional": %s, "observaciones": "xxxxxx"}'),
                 ('/api/cortes', 'POST', '{"id_repartidor": 3, "descuentos": %s, "observaciones": "xxxxxx"}'),
                 ('/api/paquetes', 'POST', '{"codigo_guia": "Z1", "destinatario": "d", "direccion_entrega": "x", "id_repartidor": %s}'),
                 ('/api/paquetes/lote', 'POST', '{"cantidad": %s}'), ('/api/paquetes/lote', 'POST', '{"cantidad": 1, "id_repartidor": %s}'),
                 ('/api/asistencia', 'POST', '{"id_usuario": %s}'), ('/api/paquetes/1/asignar', 'PATCH', '{"id_repartidor": %s}'),
                 ('/api/paquetes/1/reasignar', 'PATCH', '{"id_repartidor": %s}'), ('/api/usuarios/3', 'PUT', '{"tarifa_paquete": %s}'),
                 ('/api/usuarios/3/estado', 'PATCH', '{"activo": %s}'), ('/api/usuarios', 'POST', nuevo),
                 ('/api/usuarios', 'POST', nuevo.replace('"id_rol": 3, "tarifa_paquete": %s', '"id_rol": %s'))]
        for p, m, plantilla in casos:
            for v in malos:
                if 'activo' in plantilla and v in ('true', 'false'):
                    continue  # booleanos reales: son válidos para "activo" (la regla de paquetes pendientes se prueba aparte)
                if v == '1.5' and ('bono' in plantilla or 'descuentos' in plantilla or 'tarifa' in plantilla):
                    continue  # 1.5 es un importe válido
                s, js, _ = self.req(m, p, raw=(plantilla % v).encode(), token=t)
                self.assertTrue(400 <= s < 500, (m, p, v, s, js))
        self.assertEqual(cuentas(), base)
        # lo legítimo sigue funcionando: entero como float, cadena numérica
        self.assertEqual(self.req('POST', '/api/paquetes/lote', raw=b'{"cantidad": 2.0}', token=t)[0], 201)
        self.assertEqual(self.req('POST', '/api/paquetes/lote', raw=b'{"cantidad": "3"}', token=t)[0], 201)

    def test_textos_largos_y_json_profundo(self):
        t = self.login('admin@bdo.com.mx')
        n = self.db('SELECT COUNT(*) FROM paquetes')[0][0]
        for campo in ('destinatario', 'direccion_entrega', 'remitente', 'zona', 'codigo_postal'):
            body = {'codigo_guia': 'LARGO1', 'destinatario': 'd', 'direccion_entrega': 'x', campo: 'a' * (server.MAX_TXT + 1)}
            self.assertEqual(self.req('POST', '/api/paquetes', body, t)[0], 400, campo)
        self.assertEqual(self.req('POST', '/api/paquetes', {'codigo_guia': 'LARGO2', 'destinatario': 'a' * server.MAX_TXT, 'direccion_entrega': 'x'}, t)[0], 201)
        self.assertEqual(self.req('PUT', '/api/usuarios/3', {'nombre': 'n' * 5000}, t)[0], 400)
        self.assertEqual(self.req('POST', '/api/asistencia', {'id_usuario': 3, 'observaciones': 'o' * 5000}, t)[0], 400)
        self.assertEqual(self.req('GET', '/api/paquetes?busqueda=' + 'a' * 101, token=t)[0], 400)
        self.assertEqual(self.req('POST', '/api/auth/login', {'identificador': 'a', 'password': 'p' * 5000})[0], 400)
        self.assertEqual(self.req('POST', '/api/usuarios', {'matricula_empleado': 'L1', 'nombre': 'n', 'email': 'l@x.mx', 'password': 'p' * 5000,
                                                            'id_rol': 3, 'tarifa_paquete': 5}, t)[0], 400)
        self.assertEqual(self.db('SELECT COUNT(*) FROM paquetes')[0][0], n + 1)
        for raw in (b'{"a":' * 50000 + b'1' + b'}' * 50000, b'[' * 200000, b'{"a":' * 100000):
            self.assertEqual(self.req('POST', '/api/cortes', raw=raw, token=t)[0], 400)
        self.assertIn(self.req('GET', '/api/paquetes?busqueda=' + 'a' * 70000, token=t)[0], (400, 414))
        self.assertEqual(self.req('GET', '/api/usuarios/99999999999999999999999999/', token=t)[0], 404)
        self.assertEqual(self.req('PUT', '/api/usuarios/99999999999999999999999999', {'nombre': 'x'}, t)[0], 404)

    def test_fechas_extremas_no_revientan(self):
        t = self.login('admin@bdo.com.mx')
        for f in ('9999-12-31', '9999-12-27', '0001-01-01', '0001-01-02', '1969-12-31', '2101-01-01'):
            for p in (f'/api/nomina/semanal?id_repartidor=3&fecha={f}', f'/api/asistencia?fecha={f}', f'/api/cortes/pendientes?fecha={f}',
                      f'/api/cortes/calcular-preliminar?id_repartidor=3&fecha={f}'):
                self.assertEqual(self.req('GET', p, token=t)[0], 400, p)
        self.assertEqual(self.req('POST', '/api/asistencia', {'id_usuario': 3, 'fecha': '٢٠٢٥-٠١-٠١'}, t)[0], 400)
        self.assertEqual(self.req('POST', '/api/asistencia', {'id_usuario': 3, 'hora_entrada': '0٣:00'}, t)[0], 400)

    def test_agencia_invalida_es_400(self):
        t = self.login('admin@bdo.com.mx')
        n = self.db('SELECT COUNT(*) FROM paquetes')[0][0]
        for ag in ('Otra', 'biker', 'BDO2', 1, True):
            self.assertEqual(self.req('POST', '/api/paquetes', {'codigo_guia': 'AG1', 'destinatario': 'd', 'direccion_entrega': 'x', 'agencia': ag}, t)[0], 400, ag)
            self.assertEqual(self.req('POST', '/api/paquetes/lote', {'cantidad': 2, 'agencia': ag}, t)[0], 400, ag)
        self.assertEqual(self.db('SELECT COUNT(*) FROM paquetes')[0][0], n)
        self.assertEqual(self.req('POST', '/api/paquetes', {'codigo_guia': 'AG2', 'destinatario': 'd', 'direccion_entrega': 'x'}, t)[0], 201)
        self.assertEqual(self.db("SELECT agencia FROM paquetes WHERE codigo_guia='AG2'")[0][0], 'BDO')  # sin agencia = BDO

    def test_bodega_no_filtra_id_corte_al_operador(self):
        pid = self.paq('RECHAZADO', 3)
        self.db("INSERT INTO cortes_caja (id_repartidor, fecha_corte, id_administrador) VALUES (3, '2020-01-01', 1)")
        self.db('UPDATE paquetes SET id_corte = 1 WHERE id_paquete = ?', (pid,))
        t = self.login('operador@bdo.com.mx')
        s, js, _ = self.req('GET', '/api/bodega/rechazados', token=t)
        self.assertTrue(js['paquetes'] and all('id_corte' not in p for p in js['paquetes']))

    def test_dinero_redondeo_coherente_entre_corte_y_nomina(self):
        t = self.login('admin@bdo.com.mx')
        u = {'nombre': 'r', 'password': 'Abcdef123', 'id_rol': 3}
        s, js, _ = self.req('POST', '/api/usuarios', {**u, 'matricula_empleado': 'R-0', 'email': 'r0@x.mx', 'tarifa_paquete': 0.004}, t)
        self.assertEqual(s, 400)  # redondea a 0.00: no se acepta
        for i, tarifa in enumerate([0.01, 0.1, 0.07, 19.99, 33.335, 18.005], 1):
            s, js, _ = self.req('POST', '/api/usuarios', {**u, 'matricula_empleado': f'R-{i}', 'email': f'r{i}@x.mx', 'tarifa_paquete': tarifa}, t)
            self.assertEqual(s, 201, (tarifa, js))
            rid = js['id_usuario']
            self.assertEqual(self.db('SELECT tarifa_paquete FROM usuarios WHERE id_usuario=?', (rid,))[0][0], round(tarifa, 2))
            for _ in range(23):
                self.paq('ENTREGADO', rid, f'{HOY()} 09:00:00')
            esperado = round(23 * round(tarifa, 2), 2)
            nom = self.req('GET', f'/api/nomina/semanal?id_repartidor={rid}', token=t)[1]
            self.assertEqual(nom['hoy']['paga'], esperado, tarifa)
            s, js, _ = self.req('POST', '/api/cortes', {'id_repartidor': rid, 'bono_adicional': 0.01, 'descuentos': 0.004, 'observaciones': 'redondeo'}, t)
            self.assertEqual(s, 201, js)
            c = js['corte']
            self.assertEqual((c['subtotal_entregas'], c['bono_adicional'], c['descuentos']), (esperado, 0.01, 0.0))
            self.assertEqual(c['total_pagar'], round(esperado + 0.01, 2))
            nom = self.req('GET', f'/api/nomina/semanal?id_repartidor={rid}', token=t)[1]
            self.assertEqual((nom['totales']['paga'], nom['totales']['liquidado']), (esperado, esperado))


class TestConcurrencia(Fase2):
    def hilos(self, fns):
        res, barrera = [None] * len(fns), threading.Barrier(len(fns))

        def run(i, f):
            barrera.wait()
            res[i] = f()
        hs = [threading.Thread(target=run, args=(i, f)) for i, f in enumerate(fns)]
        [h.start() for h in hs]
        [h.join() for h in hs]
        return res

    def test_20_escrituras_paralelas_sin_database_is_locked(self):
        t = self.tokens()
        fns = [lambda i=i: self.req('POST', '/api/paquetes', {'codigo_guia': f'PAR-{i}', 'destinatario': 'd', 'direccion_entrega': 'x'}, t['ope'])[0]
               for i in range(20)]
        fns += [lambda: self.req('GET', '/api/paquetes', token=t['adm'])[0] for _ in range(10)]
        fns += [lambda: self.req('GET', '/api/dashboard/metricas', token=t['adm'])[0] for _ in range(5)]
        fns += [lambda i=i: self.req('POST', '/api/asistencia', {'id_usuario': 3, 'observaciones': f'o{i}'}, t['ope'])[0] for i in range(5)]
        res = self.hilos(fns)
        self.assertEqual(res, [201] * 20 + [200] * 20)
        self.assertEqual(self.db("SELECT COUNT(*) FROM paquetes WHERE codigo_guia LIKE 'PAR-%'")[0][0], 20)
        self.assertEqual(self.db("SELECT COUNT(*) FROM bitacora_movimientos b JOIN paquetes p USING(id_paquete) WHERE p.codigo_guia LIKE 'PAR-%'")[0][0], 20)

    def test_login_no_retiene_el_bloqueo_de_escritura(self):
        t = self.login('operador@bdo.com.mx')

        def lento(pwd, almacenado):
            time.sleep(1.5)
            return True, False
        with mock.patch.object(server, 'verify_password', lento):
            res = {}
            h = threading.Thread(target=lambda: res.update(r=self.req('POST', '/api/auth/login', {'identificador': 'admin@bdo.com.mx', 'password': PWD})[0]))
            h.start()
            time.sleep(0.4)  # el login ya está verificando
            ini = time.monotonic()
            s = self.req('POST', '/api/paquetes', {'codigo_guia': 'RAPIDO', 'destinatario': 'd', 'direccion_entrega': 'x'}, t)[0]
            dur = time.monotonic() - ini
            h.join()
        self.assertEqual((s, res['r']), (201, 200))
        self.assertLess(dur, 1.0)

    def test_logins_paralelos(self):
        ids = ['admin@bdo.com.mx', 'operador@bdo.com.mx', 'repartidor1@bdo.com.mx', 'repartidor2@bdo.com.mx']
        res = self.hilos([lambda i=i: self.req('POST', '/api/auth/login', {'identificador': ids[i % 4], 'password': PWD})[0] for i in range(24)])
        self.assertEqual(set(res), {200})

    def test_doble_entrega_gana_uno(self):
        t = self.tokens()
        pid = self.paq('EN_RUTA', 3)
        ent = lambda tok: (lambda: self.req('PATCH', f'/api/paquetes/{pid}/estatus', {'nuevo_estado': 'ENTREGADO'}, tok)[0])
        res = self.hilos([ent(t['adm']), ent(t['ope']), ent(t['adm']), ent(t['rep1'])])
        self.assertEqual(sorted(res), [200, 403, 409, 409])
        self.assertEqual(self.db("SELECT COUNT(*) FROM bitacora_movimientos WHERE id_paquete=? AND estado_nuevo='ENTREGADO'", (pid,))[0][0], 1)

    def test_asignar_contra_entregar(self):
        t = self.tokens()
        for _ in range(6):
            pid = self.paq('ASIGNADO', 3)
            res = self.hilos([lambda: self.req('PATCH', f'/api/paquetes/{pid}/estatus', {'nuevo_estado': 'ENTREGADO'}, t['adm'])[0],
                              lambda: self.req('PATCH', f'/api/paquetes/{pid}/asignar', {'id_repartidor': 4}, t['ope'])[0]])
            self.assertIn(tuple(res), [(200, 409), (200, 200), (409, 200)], res)
            est, rep = self.db('SELECT estado_paquete, id_repartidor FROM paquetes WHERE id_paquete=?', (pid,))[0]
            ultimo = self.db('SELECT estado_nuevo, id_repartidor FROM bitacora_movimientos WHERE id_paquete=? ORDER BY id_bitacora DESC LIMIT 1', (pid,))[0]
            self.assertEqual((est, rep), tuple(ultimo))
            if res[0] == 200 and res[1] == 409:
                self.assertEqual((est, rep), ('ENTREGADO', 3))
            elif res[0] == 409 and res[1] == 200:
                self.assertEqual((est, rep), ('ASIGNADO', 4))

    def test_liquidar_todo_concurrente_paga_una_vez(self):
        t = self.login('admin@bdo.com.mx')
        self.paq('ENTREGADO', 3, f'{HOY()} 08:00:00')
        self.paq('ENTREGADO', 4, f'{HOY()} 08:00:00')
        res = self.hilos([lambda: self.req('POST', '/api/cortes/liquidar-todo', {}, t)[1]['cantidad'] for _ in range(3)])
        self.assertEqual(sorted(res), [0, 0, 2])
        self.assertEqual(self.db('SELECT COUNT(*) FROM cortes_caja')[0][0], 2)

    def test_cuerpo_incompleto_no_cuelga_el_hilo(self):
        with mock.patch.object(server.RequestHandler, 'timeout', 1):
            c = socket.create_connection(('127.0.0.1', self.port), timeout=5)
            c.sendall(b'POST /api/auth/login HTTP/1.1\r\nHost: x\r\nContent-Length: 100\r\n\r\n{"a"')
            ini = time.monotonic()
            resp = c.recv(4096)
            c.close()
        self.assertLess(time.monotonic() - ini, 4)
        self.assertIn(b' 408 ', resp.split(b'\r\n')[0])


class TestTiempo(Fase2):
    def test_frontera_de_medianoche(self):
        t = self.login('admin@bdo.com.mx')
        self.paq('ENTREGADO', 5, f'{AYER()} 23:59:59')
        self.paq('ENTREGADO', 5, f'{HOY()} 00:00:00')
        self.assertEqual(self.prelim(t, 5, AYER())['entregas_pendientes'], 1)
        self.assertEqual(self.prelim(t, 5, HOY())['entregas_pendientes'], 2)
        self.assertEqual(self.prelim(t, 5, AYER())['metricas']['entregados'], 1)
        self.assertEqual(self.prelim(t, 5, HOY())['metricas']['entregados'], 1)

    def test_reloj_python_y_sqlite_coinciden(self):
        t = self.tokens()
        pid = self.paq('EN_RUTA', 3)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{pid}/estatus', {'nuevo_estado': 'ENTREGADO'}, t['adm'])[0], 200)
        self.assertEqual(self.db("SELECT date(fecha_entrega) = date('now','localtime') AND date(fecha_entrega) = ? FROM paquetes WHERE id_paquete=?", (HOY(), pid))[0][0], 1)
        self.assertEqual(self.db("SELECT date(fecha_movimiento) FROM bitacora_movimientos WHERE id_paquete=?", (pid,))[0][0], HOY())


class TestHistoricos(Fase2):
    def test_repartidor_desactivado_con_historial(self):
        t = self.tokens()
        adm = t['adm']
        e1, e2, rz = self.paq('ENTREGADO', 5, f'{HOY()} 09:00:00'), self.paq('ENTREGADO', 5, f'{HOY()} 10:00:00'), self.paq('RECHAZADO', 5)
        self.db("INSERT INTO bitacora_movimientos (id_paquete, estado_anterior, estado_nuevo, id_usuario, id_repartidor) VALUES (?, 'EN_RUTA', 'RECHAZADO', 2, 5)", (rz,))
        s, js, _ = self.req('PATCH', '/api/usuarios/5/estado', {'activo': False}, adm)
        self.assertEqual(s, 200, js)
        self.assertEqual(self.req('POST', '/api/auth/login', {'identificador': 'repartidor3@bdo.com.mx', 'password': PWD})[0], 403)
        paqs = self.req('GET', '/api/paquetes?id_repartidor=5', token=adm)[1]['paquetes']
        self.assertEqual({p['id_paquete'] for p in paqs}, {e1, e2, rz})
        self.assertTrue(all(p['nombre_repartidor'] for p in paqs))
        self.assertEqual(self.req('GET', f'/api/paquetes/{e1}/historial', token=adm)[0], 200)
        pend = {r['id_usuario']: r for r in self.req('GET', '/api/cortes/pendientes', token=adm)[1]['repartidores']}
        self.assertEqual((pend[5]['activo'], pend[5]['entregas_pendientes']), (False, 2))
        self.assertEqual(self.req('GET', '/api/nomina/semanal?id_repartidor=5', token=adm)[0], 200)
        # no se le puede asignar ni reasignar nada
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{self.paq()}/asignar', {'id_repartidor': 5}, t['ope'])[0], 400)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{rz}/reasignar', {'id_repartidor': 5}, t['ope'])[0], 400)
        self.assertNotIn(5, [r['id_usuario'] for r in self.req('GET', '/api/usuarios/repartidores-activos', token=adm)[1]['repartidores']])
        # se le puede pagar y luego desaparece de pendientes
        s, js, _ = self.req('POST', '/api/cortes', {'id_repartidor': 5}, adm)
        self.assertEqual((s, js['total_pagar']), (201, 36.0))
        self.assertNotIn(5, [r['id_usuario'] for r in self.req('GET', '/api/cortes/pendientes', token=adm)[1]['repartidores']])
        # reactivar lo devuelve a la operación
        self.assertEqual(self.req('PATCH', '/api/usuarios/5/estado', {'activo': True}, adm)[0], 200)
        self.assertEqual(self.req('POST', '/api/auth/login', {'identificador': 'repartidor3@bdo.com.mx', 'password': PWD})[0], 200)

    def test_cambio_de_tarifa_no_altera_lo_ya_pagado(self):
        t = self.login('admin@bdo.com.mx')
        self.paq('ENTREGADO', 5, f'{HOY()} 08:00:00')
        self.paq('ENTREGADO', 5, f'{HOY()} 08:30:00')
        self.assertEqual(self.req('POST', '/api/cortes', {'id_repartidor': 5}, t)[0], 201)
        self.assertEqual(self.req('PUT', '/api/usuarios/5', {'tarifa_paquete': 50}, t)[0], 200)
        self.paq('ENTREGADO', 5, f'{HOY()} 09:00:00')
        nom = self.req('GET', '/api/nomina/semanal?id_repartidor=5', token=t)[1]
        self.assertEqual((nom['hoy']['entregados'], nom['hoy']['paga']), (3, 86.0))
        self.assertEqual((nom['totales']['liquidado'], nom['totales']['pendiente']), (36.0, 50.0))
        self.assertEqual(self.db('SELECT tarifa_aplicada, total_pagar FROM cortes_caja')[0][:], (18.0, 36.0))
        self.assertEqual(self.prelim(t, 5)['subtotal_entregas'], 50.0)

    def test_corte_despues_de_revertir(self):
        t = self.login('admin@bdo.com.mx')
        p1, p2 = self.paq('ENTREGADO', 5, f'{HOY()} 08:00:00'), self.paq('ENTREGADO', 5, f'{HOY()} 08:30:00')
        rev = lambda pid, m: self.req('PATCH', f'/api/paquetes/{pid}/estatus', {'nuevo_estado': 'EN_RUTA', 'motivo_incidencia': m}, t)[0]
        self.assertEqual(rev(p1, 'error de captura'), 200)
        pre = self.prelim(t, 5)
        self.assertEqual((pre['entregas_pendientes'], pre['subtotal_entregas'], pre['metricas']['entregados']), (1, 18.0, 1))
        s, js, _ = self.req('POST', '/api/cortes', {'id_repartidor': 5}, t)
        self.assertEqual((s, js['total_pagar'], js['corte']['total_entregados']), (201, 18.0, 1))
        self.assertIsNone(self.db('SELECT id_corte FROM paquetes WHERE id_paquete=?', (p1,))[0][0])
        # lo pagado ya no se revierte; lo revertido y reentregado después no se paga dos veces
        self.assertEqual(rev(p2, 'otro error'), 409)
        self.assertEqual(self.req('PATCH', f'/api/paquetes/{p1}/estatus', {'nuevo_estado': 'ENTREGADO'}, t)[0], 200)
        self.assertEqual(self.req('POST', '/api/cortes', {'id_repartidor': 5}, t)[0], 409)  # ya hay corte de hoy: no se sobrescribe
        self.assertEqual(self.prelim(t, 5)['entregas_pendientes'], 1)
        self.assertEqual(self.db('SELECT SUM(total_pagar) FROM cortes_caja')[0][0], 18.0)
        self.assertEqual(rev(p1, 'otra vez'), 200)
        self.assertEqual(self.prelim(t, 5)['entregas_pendientes'], 0)


class TestReinicio(Base):
    def test_sesiones_sobreviven_y_los_indices_no_se_duplican(self):
        t = self.login('admin@bdo.com.mx')
        for _ in range(3):
            server.init_database(demo=True)
        self.assertEqual(self.req('GET', '/api/auth/perfil', token=t)[0], 200)
        idx = [r[0] for r in self.db("SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'ix_%'")]
        self.assertEqual(len(idx), len(set(idx)))
        self.assertGreaterEqual(len(idx), 5)

    def _legada(self):
        p = os.path.join(self.tmp.name, 'legada.db')
        c = sqlite3.connect(p)
        c.executescript("""
        CREATE TABLE paquetes (id_paquete INTEGER PRIMARY KEY AUTOINCREMENT, codigo_guia TEXT UNIQUE NOT NULL, remitente TEXT,
            destinatario TEXT NOT NULL, direccion_entrega TEXT NOT NULL, codigo_postal TEXT NOT NULL, zona TEXT NOT NULL, id_repartidor INTEGER,
            estado_paquete TEXT NOT NULL DEFAULT 'EN_BODEGA', motivo_incidencia TEXT, fecha_ingreso TEXT, fecha_entrega TEXT);
        INSERT INTO paquetes (codigo_guia, destinatario, direccion_entrega, codigo_postal, zona, id_repartidor, estado_paquete, fecha_entrega)
            VALUES ('L1', 'd', 'x', '1', 'z', 2, 'ENTREGADO', '2025-01-10 10:00:00');
        """)
        c.commit()
        c.close()
        return p

    def test_migracion_legada_dos_veces_es_identica(self):
        server.DB_FILE = self._legada()
        os.environ['ADMIN_PASSWORD'] = 'ClaveInicial99'
        try:
            server.init_database()
        finally:
            del os.environ['ADMIN_PASSWORD']

        def volcado():
            c = sqlite3.connect(server.DB_FILE)
            filas = [l for l in c.iterdump() if not l.startswith('INSERT INTO "usuarios"')]  # el hash del admin lleva sal
            c.close()
            return filas
        a = volcado()
        server.init_database()
        server.init_database()
        self.assertEqual(a, volcado())

    def test_migracion_fallida_no_deja_columnas_a_medias(self):
        server.DB_FILE = self._legada()
        with mock.patch.object(server, 'hash_password', side_effect=RuntimeError('boom')):
            with self.assertRaises(RuntimeError):
                server.init_database()
        cols = [r[1] for r in self.db('PRAGMA table_info(paquetes)')]
        # sin la columna no hay riesgo de que el relleno se pierda y lo ya liquidado se pague de nuevo
        self.assertNotIn('id_corte', cols)
        self.assertNotIn('agencia', cols)


class TestRendimiento(Fase2):
    N = 5000

    def test_5000_paquetes_get_principales_bajo_300ms(self):
        c = server.get_conn()
        for i in range(8):
            c.execute("""INSERT INTO usuarios (matricula_empleado, nombre, apellidos, email, password_hash, id_rol, tarifa_paquete, agencia_asignada)
                         VALUES (?, 'Rep', ?, ?, 'x', 3, 18, 'BDO')""", (f'PERF-{i}', f'Perf{i}', f'perf{i}@x.mx'))
        reps = [r[0] for r in c.execute('SELECT id_usuario FROM usuarios WHERE id_rol = 3')]
        estados = ['EN_BODEGA', 'ASIGNADO', 'EN_RUTA', 'ENTREGADO', 'ENTREGADO', 'RECHAZADO', 'NO_ENTREGADO', 'DEVUELTO']
        pk = []
        for i in range(self.N):
            est = estados[i % 8]
            rep = None if est in ('EN_BODEGA', 'DEVUELTO') else reps[i % len(reps)]
            dia = (date.today() - timedelta(days=i % 40)).isoformat()
            pk.append((f'PERF{i:07d}', 'Dest ' + str(i), 'Calle ' + str(i), '56530', f'Zona {i % 30}', rep, est, ['Biker', 'Juquila', 'BDO'][i % 3],
                       f'{dia} 10:00:00' if est == 'ENTREGADO' else None))
        c.executemany("""INSERT INTO paquetes (codigo_guia, destinatario, direccion_entrega, codigo_postal, zona, id_repartidor, estado_paquete,
                         agencia, fecha_entrega) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""", pk)
        bit = []
        for pid, est, rep, f in c.execute("SELECT id_paquete, estado_paquete, id_repartidor, COALESCE(fecha_entrega, datetime('now','localtime')) FROM paquetes WHERE codigo_guia LIKE 'PERF%'").fetchall():
            for ant, nuevo in [(None, 'EN_BODEGA'), ('EN_BODEGA', 'ASIGNADO'), ('ASIGNADO', est)][:1 if est == 'EN_BODEGA' else 3]:
                bit.append((pid, ant, nuevo, 2, rep, f))
        c.executemany('INSERT INTO bitacora_movimientos (id_paquete, estado_anterior, estado_nuevo, id_usuario, id_repartidor, fecha_movimiento) VALUES (?,?,?,?,?,?)', bit)
        c.commit()
        c.close()
        t = self.login('admin@bdo.com.mx')
        rutas = ['/api/paquetes', '/api/paquetes?estado=EN_RUTA', '/api/paquetes?busqueda=Dest%2012', '/api/dashboard/metricas', '/api/agencias/resumen',
                 '/api/bodega/rechazados', '/api/cortes/pendientes', '/api/cortes/calcular-preliminar?id_repartidor=3', '/api/nomina/semanal?id_repartidor=3',
                 '/api/usuarios/repartidores-activos', '/api/paquetes/PERF0004999/historial', '/api/paquetes/4999/historial', '/api/cortes', '/api/usuarios']
        res = {}
        for p in rutas:
            tiempos = []
            for _ in range(3):
                ini = time.perf_counter()
                s, js, _ = self.req('GET', p, token=t)
                tiempos.append(time.perf_counter() - ini)
                self.assertEqual(s, 200, p)
            res[p] = statistics.median(tiempos)
        print('\n[PERF 5000 paquetes, mediana de 3] ' + ' | '.join(f'{k} {v * 1000:.0f}ms' for k, v in res.items()), file=sys.stderr)
        for p, v in res.items():
            self.assertLess(v, 0.3, (p, v))
        ini = time.perf_counter()
        self.assertEqual(self.req('POST', '/api/cortes/liquidar-todo', {}, t)[0], 200)
        print(f'[PERF] liquidar-todo {1000 * (time.perf_counter() - ini):.0f}ms', file=sys.stderr)


if __name__ == '__main__':
    unittest.main()
