# 📦 Sistema Web de Gestión Logística de Paquetes Mercado Libre y Control Operativo de Repartidores

**Tecnológico de Estudios Superiores de Ixtapaluca (TESI)**  
**División de Ingeniería en Sistemas Computacionales**  
**Proyecto de Residencias Profesionales 2026**  
**Empresa:** BDO Soluciones Efectivas (Zoquiapan, Ixtapaluca, Méx.)  
**Residente:** David Eduardo Gil Matias (Matrícula: `202219822`)  
**Coordinador General / Asesor Externo:** Lic. Eduardo López Mendoza  
**Asesora Interna:** Mtra. Yahilt Hernández Hernández  

---

## 🚀 Descripción del Proyecto

Plataforma Web integral diseñada para erradicar el control manual en hojas de cálculo (Excel) y centralizar la operación de última milla para paquetería de **Mercado Libre**:
1. **Control de Inventario y Cero Pérdidas:** Registro rápido y escaneo de códigos de guía con trazabilidad y bitácora de movimientos con fecha, hora y responsable.
2. **Asignación y Seguimiento:** Monitoreo en tiempo real de qué repartidor lleva cada paquete, paquetes en bodega, entregas y motivos de rechazo/incidencia.
3. **Cálculo de la Paga y Corte de Caja Diario (Finanzas):** Liquidación automatizada según paquetes entregados con tarifa personalizada (\$18-\$20 MXN), bonos y deducciones, generando comprobantes y reportes formales descargables e imprimibles.
4. **Diseño Ejecutivo "Dark Teal Glassmorphic":** Interfaz futurista inspirada en tableros de control SaaS de alto rendimiento, optimizada con visualización analítica (Chart.js), filtros tipo pill y modo responsivo.

---

## 🎨 Características de la Interfaz

* **Estética Glassmorphic en tonos Dark Cyan & Deep Teal** con desenfoque de fondo (*Backdrop Blur*), bordes luminosos y tipografía *Plus Jakarta Sans*.
* **Gráfica de Comisiones y Despacho:** Gráfica interactiva de barras (*Chart.js*) con volumen de entregas y comisiones.
* **Donut de Efectividad ("Who keeps what"):** Medidor circular que visualiza la tasa de efectividad de entregas (84%+) vs paquetes en ruta vs devoluciones.
* **Tabla Dinámica "Agent Payouts":** Filtros inmediatos por estado (`All`, `Due`, `Overdue`, `Paid`), cálculo automático de compensación y botón de emisión de recibos.
* **Escáner Rápido:** Formulario de escaneo continuo con retorno de audio sintético (Web Audio API) para emular la pistola lectora de almacén.
* **Exportación CSV Real:** Generación directa de reportes descargables compatibles con Microsoft Excel (codificación UTF-8 con BOM).

---

## 🛠️ Tecnologías Empleadas

* **Frontend:** HTML5 semántico, Tailwind CSS (CDN), Chart.js, FontAwesome 6, JavaScript Vanilla moderno (ES6+).
* **Backend:** Arquitectura dual lista para producción:
  - **Servidor de Ejecución Inmediata:** Python 3.11 (`server.py`) con base de datos relacional SQLite (`logistica.db`).
  - **Servidor Empresarial para Reporte:** Node.js v20+, Express.js, JWT, BCrypt, MySQL (`backend/`).
* **Base de Datos:** Modelo relacional con tablas `roles`, `usuarios`, `asistencia`, `paquetes`, `cortes_caja` y `bitacora_movimientos`.

---

## ⚡ Instrucciones de Ejecución

### Opción 1: Ejecución con 1 solo Clic (Windows)
Haz doble clic sobre el archivo:
```text
iniciar_sistema.bat
```
El navegador se abrirá automáticamente en: `http://localhost:5000`

### Opción 2: Desde la Terminal
```powershell
# En la carpeta raíz del proyecto:
python server.py
```

### Opción 3: Subida a GitHub y Hosting Estático (GitHub Pages / Vercel)
El frontend cuenta con un sistema híbrido que funciona tanto con la API de Python/Node.js como de forma autónoma en cualquier servidor estático:
```powershell
git init
git add .
git commit -m "feat: Sistema de gestion logistica Mercado Libre al 80% completado"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/sistema-logistica-tesi.git
git push -u origin main
```

---

## 🔑 Credenciales Predeterminadas de Prueba

| Rol | Correo / Matrícula | Contraseña | Tarifa por Paquete |
| :--- | :--- | :--- | :--- |
| **Administrador General** | `admin@bdo.com.mx` / `ADM-001` | `Admin1234#` | N/A |
| **Operador de Almacén** | `operador@bdo.com.mx` / `OPE-001` | `Admin1234#` | N/A |
| **Repartidor 1** | `repartidor1@bdo.com.mx` / `REP-001` | `Admin1234#` | \$20.00 MXN |
| **Repartidor 2** | `repartidor2@bdo.com.mx` / `REP-002` | `Admin1234#` | \$18.00 MXN |

---

## 📄 Estructura del Repositorio

```text
sistema-logistica-tesi/
├── iniciar_sistema.bat      # Lanzador automático para Windows
├── server.py               # Servidor Web & API REST con SQLite
├── logistica.db            # Base de datos relacional SQLite
├── README.md               # Documentación y manual de instalación
├── frontend/               # Código cliente
│   ├── index.html          # Interfaz Dark Teal Glassmorphism
│   ├── css/
│   │   └── custom.css      # Estilos y efectos de desenfoque de cristal
│   └── js/
│       └── app.js          # Lógica, Chart.js, CSV export y escáner
└── backend/                # Código fuente para entrega de tesis en Node.js
    ├── package.json
    ├── .env
    └── src/
        ├── database/schema.sql
        ├── controllers/
        ├── middlewares/
        └── routes/
```
