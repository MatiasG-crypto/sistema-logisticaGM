# Sistema Web de Gestión Logística de Paquetes Mercado Libre y Control Operativo de Repartidores

**Tecnológico de Estudios Superiores de Ixtapaluca (TESI)**  
**División de Ingeniería en Sistemas Computacionales**  
**Proyecto de Residencias Profesionales 2026**  
**Empresa:** BDO Soluciones Efectivas (Zoquiapan, Ixtapaluca, Méx.)  
**Residente:** David E Gil (Matrícula: `202219822`)  
**Coordinador General / Asesor Externo:** Lic. Eduardo López Mendoza  
**Asesora Interna:** Mtra. Yahilt Hernández Hernández  

---

## Descripción del Proyecto

Plataforma web para sustituir el control manual en hojas de cálculo y centralizar la operación de última milla de paquetería de **Mercado Libre**:
1. **Control de inventario y trazabilidad:** registro de guías (individual y por lote de agencia) y bitácora de movimientos con fecha, hora, responsable y repartidor.
2. **Asignación y seguimiento:** qué repartidor lleva cada paquete, paquetes en bodega, entregas y motivos de rechazo; reasignación en bodega para un segundo intento.
3. **Nómina y corte de caja:** liquidación según paquetes entregados con la tarifa de cada repartidor, bonos y descuentos. Cada entrega se paga una sola vez; una entrega tardía se paga en el siguiente corte; los rechazos se atribuyen al repartidor original.
4. **Roles:** Administrador, Operador y Repartidor, cada uno solo con los módulos que le corresponden.

> Estado: el sistema está probado con una suite automatizada y con datos de demostración. La aceptación por parte del personal de BDO está pendiente.

---

## Características de la interfaz

* Estilo oscuro tipo vidrio (Dark Teal) con tipografía Plus Jakarta Sans, adaptable a móvil.
* Módulo "Corte general de nómina": tarjetas (entregas del mes, nómina liquidada, pendiente por liquidar, tarifa promedio, repartidores activos), gráfica de nómina y entregas por mes y gráfica de distribución de paquetes por estado (Chart.js). Los datos son reales, no cifras fijas.
* Tabla "Pagos a repartidores" con filtros `Todos`, `Pendientes`, `Con rechazos` y `Pagados`, botón "Liquidar" por repartidor y "Liquidar todo pendiente".
* "Nómina y cobro": cobro del día, acumulado semanal, efectividad y desglose día por día, con "Imprimir recibo semanal".
* Registro de guías con aviso sonoro (Web Audio API); sirve un lector de código de barras que emule teclado (no probado con lector físico).
* Exportación a CSV (UTF-8 con BOM, compatible con Excel) de inventario y cortes.

---

## Tecnologías

* **Frontend:** HTML5, Tailwind CSS (CDN), Chart.js (CDN), FontAwesome 6 (CDN) y JavaScript vanilla. **El navegador necesita internet** para cargar estas bibliotecas.
* **Backend activo:** Python 3.10+ solo con biblioteca estándar (`server.py`) y SQLite (`logistica.db`). Sin dependencias que instalar. Contraseñas con scrypt y sesiones con token opaco de 8 horas guardado como hash.
  - `backend/` (Node.js, Express, MySQL) es una referencia sin terminar; **no** es el servidor en uso. Usa `backend/.env.example` como plantilla si se retoma.
* **Base de datos:** tablas `roles`, `usuarios`, `asistencia`, `paquetes`, `bitacora_movimientos`, `cortes_caja` y `sesiones`.

---

## Ejecución

### Windows, un clic
Doble clic en `iniciar_sistema.bat`. Se abre `http://localhost:5000`.

### Terminal
```powershell
python server.py           # base vacía: crea solo el administrador ADM-001
python server.py --demo    # solo con base vacía: datos de demostración
```

### Advertencia de red (LAN)
El servidor usa **HTTP sin cifrado** y, por omisión, escucha en todas las interfaces. Úsalo solo en una red de confianza o detrás de un proxy inverso con HTTPS. Para un solo equipo, inicia con `HOST=127.0.0.1`.

### Hosting
GitHub Pages / Vercel **no sirven**: la aplicación necesita `server.py` y la base SQLite, y no tiene modo sin conexión. Para publicar el código usa `subir_a_github.bat` o la guía `GUIA_GITHUB_COLABORACION.md` (secretos y base de datos están en `.gitignore`).

---

## Primer inicio y credenciales

* Con la base vacía solo se crea el administrador `ADM-001` / `admin@bdo.com.mx`.
* Su contraseña viene de la variable de entorno `ADMIN_PASSWORD` (mínimo 8 caracteres); si no existe, se genera una al azar y se muestra **una sola vez** en la consola.
* El sistema obliga a cambiar la contraseña en el primer inicio de sesión (también tras un restablecimiento).
* `--demo` carga usuarios de demostración para pruebas (la contraseña demo está en la consola del servidor y en `server.py`); no usar en producción.
* Variables de entorno: `LOGISTICA_DB` (ruta de la base), `PORT`, `HOST`, `ADMIN_PASSWORD`.
* Las cuentas con hash antiguo deben cambiar su contraseña al iniciar sesión.

---

## Respaldo y restauración

```powershell
respaldar.bat              # o: python respaldar.py
```
Crea `respaldos/logistica-AAAAMMDD-HHMMSS.db` (copia en línea con verificación de integridad; se conservan los 30 más recientes). Variables opcionales: `LOGISTICA_DB`, `RESPALDOS_DIR`. `respaldar.bat` trae el comando `schtasks` para programarlo a diario a las 02:00.

Restaurar: 1) detener el servidor; 2) copiar el respaldo elegido sobre `logistica.db`; 3) borrar `logistica.db-wal` y `logistica.db-shm` si existen; 4) iniciar el servidor.

---

## Pruebas

```powershell
python -m unittest
```
Ejecuta `test_server.py` y `test_respaldar.py` sobre bases temporales (no tocan `logistica.db`). Última ejecución: 80 pruebas, OK.

---

## Documentación

* [`API.md`](API.md): contrato de la API REST (rutas, roles, códigos de error, reglas de nómina).
* [`MANUAL_USUARIO.md`](MANUAL_USUARIO.md): guía de uso por rol.
* [`DOCUMENTACION_COMPLETA_PROYECTO_TESI.md`](DOCUMENTACION_COMPLETA_PROYECTO_TESI.md): informe técnico de la residencia.
* [`GUIA_GITHUB_COLABORACION.md`](GUIA_GITHUB_COLABORACION.md): subir el proyecto y trabajar en equipo.

---

## Estructura del repositorio

```text
sistema-logisticaGM/
├── iniciar_sistema.bat       # Lanzador para Windows
├── server.py                 # Servidor web + API REST + SQLite (sirve frontend/)
├── respaldar.py / .bat       # Respaldo en línea de la base
├── test_server.py            # Pruebas del servidor y la API
├── test_respaldar.py         # Pruebas del respaldo
├── subir_a_github.bat        # Script de ayuda para publicar
├── API.md                    # Contrato de la API
├── MANUAL_USUARIO.md         # Manual por rol
├── README.md
├── DOCUMENTACION_COMPLETA_PROYECTO_TESI.md
├── GUIA_GITHUB_COLABORACION.md
├── logistica.db              # Base SQLite (local, no se versiona)
├── respaldos/                # Respaldos (local, no se versiona)
├── frontend/
│   ├── index.html
│   ├── css/custom.css
│   └── js/app.js
└── backend/                  # Referencia Node.js/MySQL sin terminar (no en uso)
    ├── package.json
    ├── .env.example
    └── src/
```
