# TECNOLÓGICO DE ESTUDIOS SUPERIORES DE IXTAPALUCA
## DIVISIÓN DE INGENIERÍA EN SISTEMAS COMPUTACIONALES
### INFORME TÉCNICO Y DOCUMENTACIÓN COMPLETA DE RESIDENCIA PROFESIONAL

---

**TÍTULO DEL PROYECTO:**  
# "Sistema Web de Gestión Logística de Paquetes Mercado Libre y Control Operativo de Repartidores"

**EMPRESA RECEPTORA:** BDO Soluciones Efectivas S.A. de C.V.  
**UBICACIÓN:** Carr. Federal México-Puebla km 31.5, Zoquiapan, 56530 Ixtapaluca, Estado de México  
**RESIDENTE / ALUMNO:** Gil Matias David Eduardo  
**MATRÍCULA:** 202219822  
**CARRERA:** Ingeniería en Sistemas Computacionales  
**ASESOR EXTERNO:** Lic. Eduardo López Mendoza (Coordinador General de Operaciones)  
**ASESORA INTERNA:** Mtra. Yahilt Hernández Hernández  
**ASESORA METODOLÓGICA:** Mtra. Maribel García de la Rosa  
**JEFE DE DIVISIÓN:** Mtro. Ebner Juárez Ezeta  
**PERIODO DE DESARROLLO:** Septiembre 2026 – Enero 2027  

---

## ÍNDICE GENERAL

1. [RESUMEN EJECUTIVO](#1-resumen-ejecutivo)
2. [INTRODUCCIÓN Y MARCO CONTEXTUAL](#2-introducción-y-marco-contextual)
3. [PLANTEAMIENTO DEL PROBLEMA Y JUSTIFICACIÓN](#3-planteamiento-del-problema-y-justificación)
4. [OBJETIVOS DEL PROYECTO](#4-objetivos-del-proyecto)
5. [ESPECIFICACIÓN DE REQUERIMIENTOS DEL SISTEMA](#5-especificación-de-requerimientos-del-sistema)
6. [ARQUITECTURA DE SOFTWARE Y MATRIZ DE ROLES (RBAC)](#6-arquitectura-de-software-y-matriz-de-roles-rbac)
7. [DISEÑO DE BASE DE DATOS RELACIONAL (MODELO E-R)](#7-diseño-de-base-de-datos-relacional-modelo-e-r)
8. [ESPECIFICACIÓN EXHAUSTIVA DE LA API REST](#8-especificación-exhaustiva-de-la-api-rest)
9. [DESCRIPCIÓN DE MÓDULOS E INTERFACES DESARROLLADAS](#9-descripción-de-módulos-e-interfaces-desarrolladas)
10. [PORTAL DEL REPARTIDOR Y CÁLCULO DE NÓMINA](#10-portal-del-repartidor-y-cálculo-de-nómina)
11. [MANUAL TÉCNICO DE INSTALACIÓN Y PUESTA EN MARCHA](#11-manual-técnico-de-instalación-y-puesta-en-marcha)
12. [PRUEBAS Y RESULTADOS OBTENIDOS](#12-pruebas-y-resultados-obtenidos)
13. [CONCLUSIONES Y TRABAJO FUTURO](#13-conclusiones-y-trabajo-futuro)
14. [REFERENCIAS BIBLIOGRÁFICAS](#14-referencias-bibliográficas)

---

## 1. RESUMEN EJECUTIVO

El presente informe documenta el desarrollo integral, implementación y puesta en marcha del **"Sistema Web de Gestión Logística de Paquetes Mercado Libre y Control Operativo de Repartidores"**, desarrollado como proyecto de Residencia Profesional en la empresa **BDO Soluciones Efectivas**, estación logística Zoquiapan, Ixtapaluca.

La plataforma está diseñada para sustituir el uso de hojas de cálculo (Excel) y registros físicos en papel, implementando una arquitectura cliente-servidor en 3 capas con control de acceso basado en roles (**RBAC**) de tres roles: Administrador, Operador y Repartidor. La puesta en producción en la empresa y su aceptación por el personal operativo están pendientes (véase la sección 12). El sistema ofrece:
1. **Un Único Administrador General:** Cuenta con el control total de la estación (alta de guías, asignación de carga, control de asistencia, catálogo de personal y liquidación de nómina). El sistema crea un solo administrador inicial y la API no permite crear otros.
2. **Portal Personalizado del Repartidor:** Cada repartidor ingresa con sus credenciales y visualiza de forma estricta y transparente **únicamente sus ingresos y su ruta**: cuánto va a cobrar al día, cuánto lleva acumulado a la semana, su porcentaje personal de efectividad de entrega y el detalle de sus paquetes asignados.
3. **Control Anti-Pérdidas y Trazabilidad:** Registro de cada código de guía de Mercado Libre y bitácora histórica de movimientos (*quién, cuándo y por qué*).
4. **Diseño Ejecutivo "Dark Teal Glassmorphism":** Interfaz inspirada en tableros analíticos modernos (*Code XR Admin*), gráficos interactivos con *Chart.js* y exportación a CSV (compatible con Excel) y recibo semanal de nómina imprimible desde el navegador.

---

## 2. INTRODUCCIÓN Y MARCO CONTEXTUAL

El comercio electrónico en México ha experimentado un crecimiento acelerado en los últimos años (AMVO, 2026), convirtiendo la distribución de mercancías en la etapa de "última milla" en un eslabón estratégico y crítico. 

La empresa **BDO Soluciones Efectivas S.A. de C.V.** opera como centro neurálgico y estación logística de paquetería para Mercado Libre en la zona oriente del Estado de México (Ixtapaluca, Ayotla, Zoquiapan, San Buenaventura, Los Héroes y Chalco). Su plantilla cuenta con personal administrativo, almacenistas y decenas de repartidores en ruta.

Diariamente se reciben camiones provenientes de centros de fulfillment (como Tepotzotlán) con cientos de paquetes que deben ser descargados, inventariados, clasificados por zona y asignados a los repartidores que asisten a la jornada. Al finalizar el día, se concilia qué paquetes fueron entregados con éxito, cuáles fueron rechazados por el comprador y cuáles regresaron a bodega, calculando la liquidación monetaria que corresponde a cada repartidor según el volumen de entregas concretadas.

---

## 3. PLANTEAMIENTO DEL PROBLEMA Y JUSTIFICACIÓN

### 3.1 Planteamiento del Problema
Antes de la implementación de esta plataforma, la empresa BDO gestionaba la operación a través de libros de Excel compartidos y notas en libretas:
* **Descuadre y Pérdida de Guías:** Al no existir validación de unicidad en tiempo real, se capturaban números de guía duplicados o se extraviaban paquetes sin saber a qué repartidor le habían sido entregados físicamente.
* **Cálculo Tardío y Propenso a Errores de la Paga:** La liquidación de los repartidores dependía de fórmulas en Excel que sufrían desajustes al mover filas, requiriendo hasta 2 horas diarias de cálculos manuales al cierre de cada turno.
* **Falta de Transparencia para los Repartidores:** Los repartidores no tenían forma de consultar durante el día cuántos paquetes llevaban entregados, cuál era su porcentaje de efectividad ni cuánto iban a cobrar al corte del día o de la semana, provocando desacuerdos y reclamos con el área de operaciones.
* **Incertidumbre en Rechazos:** Los paquetes devueltos no tenían un registro obligatorio del motivo de rechazo (*ej. domicilio cerrado, cliente no reconoce la compra, dirección inexistente*), afectando la reputación de la estación frente a Mercado Libre.

### 3.2 Justificación Técnica y Operativa
La ingeniería de software aplicada permite centralizar la información en una base de datos relacional con integridad referencial ACID. Al proveer una plataforma web responsive:
* Se agiliza la recepción en bodega mediante captura de la guía con lector de código de barras (que funciona como teclado) o por teclado, con respuesta acústica.
* Se garantiza confidencialidad y orden: los repartidores solo ven sus números personales y su corte, mientras que la administración mantiene la supervisión global.
* Se automatiza el cálculo de nómina diario y semanal, ahorrando tiempo operativo y generando un recibo semanal imprimible para uso interno.

---

## 4. OBJETIVOS DEL PROYECTO

### 4.1 Objetivo General
Desarrollar e implementar un sistema web integral de gestión logística y control operativo para la paquetería de Mercado Libre en la empresa BDO Soluciones Efectivas, que permita el registro de guías mediante escaneo, control de asistencia, seguimiento de ruta con trazabilidad de rechazos y cálculo automatizado del corte de nómina diario y acumulado semanal, tanto para la supervisión administrativa como para el portal individual de los repartidores.

### 4.2 Objetivos Específicos
1. Levantar los requerimientos funcionales y reglas de negocio del proceso de despacho y liquidación de BDO Soluciones Efectivas.
2. Diseñar un modelo de base de datos relacional robusto con tablas normalizadas para roles, usuarios, asistencia, paquetes, bitácora, cortes de nómina y sesiones.
3. Desarrollar la lógica de negocio backend con endpoints REST para autenticación segura (contraseñas con scrypt y sesiones con token opaco de 8 horas almacenado como hash), gestión de inventario y liquidación monetaria.
4. Diseñar y construir una interfaz de usuario estética, adaptable y moderna (*Dark Teal Glassmorphic*), con gráficas interactivas y tableros en tiempo real.
5. Implementar el control de acceso basado en roles (RBAC) garantizando que el sistema opere con un solo Administrador General (el inicial) con control total y que los repartidores accedan a una vista exclusiva con sus ganancias, efectividad y paquetes asignados.
6. Incorporar herramientas de exportación de datos en formato Excel (CSV) y recibo semanal de nómina imprimible.
7. Elaborar el manual técnico y la documentación formal requerida por el Tecnológico de Estudios Superiores de Ixtapaluca para la acreditación de la Residencia Profesional.

---

## 5. ESPECIFICACIÓN DE REQUERIMIENTOS DEL SISTEMA

### 5.1 Requerimientos Funcionales (RF)

* **RF-01: Autenticación Segura y Control de Acceso (RBAC):**
  Inicio de sesión mediante correo o matrícula. Contraseñas con hash scrypt y sal por usuario; la sesión usa un token opaco (8 horas) del que solo se guarda su hash. Cambio de contraseña obligatorio en el primer inicio, tras un restablecimiento y para cuentas migradas con hash antiguo. Tras 5 intentos fallidos se responde 429 temporalmente. El rol (Administrador, Operador o Repartidor) determina qué módulos y endpoints están disponibles.
* **RF-02: Regla de Administrador Único:**
  Con la base vacía se crea un solo administrador (`ADM-001` / `admin@bdo.com.mx`). Solo el administrador da de alta cuentas, y únicamente con rol Operador o Repartidor; no existe autorregistro público.
* **RF-03: Escaneo y Recepción Rápida de Guías ML:**
  Alta individual y recepción por lote (1 a 500 paquetes), con validación de guía única (409 si se repite) y aviso sonoro de confirmación. Un lector de código de barras que emule teclado puede usarse en el campo de guía; no se ha probado con un lector físico.
* **RF-04: Asignación Condicionada de Carga:**
  Solo se permite asignar paquetes a repartidores activos con asistencia de hoy `PRESENTE` o `RETARDO` (si no, la API responde 422).
* **RF-05: Trazabilidad y Bitácora Histórica (Cero Pérdidas):**
  Cada cambio de estado (`EN_BODEGA`, `ASIGNADO`, `EN_RUTA`, `ENTREGADO`, `RECHAZADO`, `NO_ENTREGADO`, `DEVUELTO`) se registra en `bitacora_movimientos` con fecha, hora, usuario que lo ejecuta, justificación y `id_repartidor` (quién tenía el paquete en ese momento).
* **RF-06: Portal Individual del Repartidor:**
  El repartidor visualiza:
  - Cuánto va a cobrar en el día actual ($\text{Entregados hoy} \times \text{Tarifa}$).
  - Cuánto lleva acumulado en la semana en curso (Lunes a Sábado; el domingo solo si hubo actividad).
  - Su porcentaje personal de efectividad de entrega: $\frac{\text{Entregados}}{\text{Asignados}} \times 100\%$.
  - Su lista de paquetes asignados para marcar entrega o reportar incidencias.
* **RF-07: Corte de Nómina General y Supervisión Administrativa:**
  El Administrador visualiza la tabla de pagos de todos los repartidores, gráficas analíticas y puede liquidar individualmente (con bono o descuento y observación) o todo lo pendiente de una fecha sin bonos ni descuentos. Reglas de pago: un corte paga una sola vez cada entrega (queda marcada con `id_corte`); las entregas posteriores a la fecha de un corte pasan al siguiente corte; no se sobrescribe un corte existente (409); los rechazos se atribuyen al repartidor que tenía el paquete en ese momento, aunque después se reasigne.
* **RF-08: Exportación y Emisión de Comprobantes:**
  Descarga de inventario y cortes a `.csv` con codificación UTF-8 con BOM, y recibo semanal imprimible desde el navegador con espacios para firma.

### 5.2 Requerimientos No Funcionales (RNF)

* **RNF-01: Seguridad y Confidencialidad:**
  Contraseñas con scrypt (n=2^14, r=8, p=1) y sal aleatoria por usuario. Sesiones con token opaco de 8 horas guardado como SHA-256 en la tabla `sesiones`; se invalidan al desactivar o restablecer la contraseña de un usuario. Límite de intentos fallidos (429), cuerpo máximo de 1 MB y validación de entradas en el servidor. Un repartidor solo accede a sus propios paquetes (404 con los ajenos) y a su propia nómina; el Operador no accede a nómina. Limitación: el servidor habla HTTP sin cifrado; para uso en red debe emplearse una red de confianza o un proxy inverso con HTTPS.
* **RNF-02: Rendimiento:**
  Objetivo: respuesta de la API menor a 300 ms en consultas e inserción de guías. Medición con 5,000 paquetes en una base de prueba: listado de paquetes 73–107 ms, dashboard 30–43 ms, nómina 18–23 ms (equipo de desarrollo; no se midió en el equipo de la empresa ni con usuarios concurrentes reales).
* **RNF-03: Usabilidad y Experiencia de Usuario (UX):**
  Interfaz responsive adaptada a pantallas móviles y de escritorio, siguiendo el patrón de diseño *Dark Teal Glassmorphism* con tipografía *Plus Jakarta Sans*.
* **RNF-04: Integridad de Datos:**
  Escrituras atómicas (si una operación falla no se guarda nada), claves foráneas activas (`PRAGMA foreign_keys=ON`), restricciones `UNIQUE` (guía, asistencia por usuario y fecha, corte por repartidor y fecha) y respaldo en línea con verificación de integridad (`respaldar.py`).
* **RNF-05: Portabilidad:**
  El sistema activo se ejecuta con Python (solo biblioteca estándar) y SQLite mediante `server.py`, que sirve también el frontend. No funciona en hostings estáticos (GitHub Pages, Vercel) ni sin conexión al servidor. El navegador necesita internet para cargar Tailwind CSS, Chart.js y FontAwesome desde CDN. La carpeta `backend/` (Node.js/Express/MySQL) es una referencia sin terminar y no es el servidor en uso.

---

## 6. ARQUITECTURA DE SOFTWARE Y MATRIZ DE ROLES (RBAC)

El sistema implementa una **Arquitectura en 3 Capas Desacopladas**:

```
+---------------------------------------------------------------+
|                    CAPA DE PRESENTACIÓN                       |
|  - HTML5 Semántico + Tailwind CSS (Estilo Dark Glassmorphism) |
|  - Vanilla JavaScript ES6+ (Reactivo y Asíncrono)             |
|  - Visualización Analítica con Chart.js                       |
+---------------------------------------------------------------+
                               |
                               | (Peticiones Asíncronas REST JSON)
                               v
+---------------------------------------------------------------+
|                 CAPA DE LÓGICA DE NEGOCIO                     |
|  - Servidor HTTP multi-hilo de la biblioteca estándar Python  |
|  - Verificación de sesión y rol por ruta (deny by default)    |
|  - Módulos: Auth, Paquetes, Asistencia, Cortes, Nómina        |
+---------------------------------------------------------------+
                               |
                               | (Conexión SQLite, escrituras transaccionales)
                               v
+---------------------------------------------------------------+
|                 CAPA DE PERSISTENCIA DE DATOS                 |
|  - SQLite 3 ('logistica.db'), único motor activo              |
|  - (Referencia sin terminar: backend/ Node.js + MySQL)        |
+---------------------------------------------------------------+
```

El rol de cada usuario se guarda en `usuarios.id_rol` (1 = ADMINISTRADOR, 2 = OPERADOR, 3 = REPARTIDOR). Cada ruta de la API declara los roles permitidos y toda ruta no declarada se rechaza.

### Matriz de Roles y Permisos (RBAC)

| Módulo / Funcionalidad | Administrador (único) | Operador de Bodega | Repartidor de Ruta |
| :--- | :---: | :---: | :---: |
| Inicio de sesión, perfil y cambio de contraseña propia | Sí | Sí | Sí |
| Corte general de nómina, liquidar, historial de cortes, dashboard | Sí | No | No |
| Nómina semanal y cobro diario | Sí (elige repartidor) | No | Sí (solo la propia) |
| Alta individual y por lote de paquetes | Sí | Sí | No |
| Inventario general, bodega y agencias | Sí | Sí | No (solo ve sus paquetes) |
| Asignar y reasignar paquetes | Sí | Sí | No |
| Iniciar ruta y marcar entregado | Sí | Sí | Sí (solo sus paquetes) |
| Rechazar / no entregado (motivo obligatorio) | Sí | Sí | Sí (solo sus paquetes) |
| Regresar a bodega y marcar DEVUELTO | Sí | Sí | No |
| Revertir una entrega (aún sin corte, con motivo) | Sí | No | No |
| Control de asistencia | Sí | Sí | No |
| Alta, edición, activación y restablecimiento de contraseña de usuarios; tarifas | Sí | No | No |
| Exportar CSV (inventario / cortes) | Sí / Sí | Inventario / No | No |
| Imprimir recibo semanal | Sí | No | Sí (el propio) |

---

## 7. DISEÑO DE BASE DE DATOS RELACIONAL (MODELO E-R)

### 7.1 Diagrama Entidad-Relación (Mermaid)

```mermaid
erDiagram
    ROLES ||--o{ USUARIOS : "agrupa"
    USUARIOS ||--o{ ASISTENCIA : "registra_diariamente"
    USUARIOS ||--o{ PAQUETES : "transporta"
    USUARIOS ||--o{ CORTES_CAJA : "recibe_pago"
    PAQUETES ||--o{ BITACORA_MOVIMIENTOS : "posee_trazabilidad"
    USUARIOS ||--o{ BITACORA_MOVIMIENTOS : "ejecuta_cambio"
    USUARIOS ||--o{ SESIONES : "inicia"
    CORTES_CAJA ||--o{ PAQUETES : "liquida"

    ROLES {
        int id_rol PK
        string nombre_rol
        string descripcion
    }

    USUARIOS {
        int id_usuario PK
        string matricula_empleado UK
        string nombre
        string apellidos
        string email UK
        string password_hash
        string agencia_asignada
        int debe_cambiar_password
        string telefono
        int id_rol FK
        decimal tarifa_paquete
        int activo
        timestamp created_at
    }

    ASISTENCIA {
        int id_asistencia PK
        int id_usuario FK
        date fecha
        time hora_entrada
        time hora_salida
        string estado
        string observaciones
    }

    PAQUETES {
        int id_paquete PK
        string codigo_guia UK
        string remitente
        string destinatario
        string direccion_entrega
        string codigo_postal
        string zona
        int id_repartidor FK
        string estado_paquete
        string motivo_incidencia
        string agencia
        string etiqueta_ruta
        string hub_estacion
        timestamp fecha_ingreso
        timestamp fecha_entrega
        timestamp fecha_rechazo
        int reasignado
        int id_corte FK
    }

    BITACORA_MOVIMIENTOS {
        int id_bitacora PK
        int id_paquete FK
        string estado_anterior
        string estado_nuevo
        int id_usuario FK
        string motivo
        timestamp fecha_movimiento
        int id_repartidor
    }

    CORTES_CAJA {
        int id_corte PK
        int id_repartidor FK
        date fecha_corte
        int total_asignados
        int total_entregados
        int total_rechazados
        int total_no_entregados
        decimal tarifa_aplicada
        decimal subtotal_entregas
        decimal bono_adicional
        decimal descuentos
        decimal total_pagar
        string estado_pago
        string observaciones
        int id_administrador FK
    }

    SESIONES {
        string token_hash PK
        int id_usuario FK
        real expira
    }
```

### 7.2 Diccionario de Datos DDL

1. **`roles`**: Almacena los niveles de acceso del sistema: `ADMINISTRADOR` (1), `OPERADOR` (2), `REPARTIDOR` (3).
2. **`usuarios`**: Personal del sistema. `tarifa_paquete` (por defecto \$18.00 MXN, configurable por el administrador) determina la compensación por entrega; `agencia_asignada` (Biker, Juquila, BDO); `debe_cambiar_password` (1 obliga a cambiar la contraseña antes de usar el sistema); `password_hash` guarda `scrypt$n$r$p$sal$hash`.
3. **`asistencia`**: Controla el marcaje diario del personal (`PRESENTE`, `RETARDO`, `FALTA`, `JUSTIFICANTE`). Posee restricción `UNIQUE(id_usuario, fecha)` para impedir registros duplicados en el mismo día.
4. **`paquetes`**: Inventario de guías de Mercado Libre. Su campo `codigo_guia` es único. Los estados permitidos son: `EN_BODEGA`, `ASIGNADO`, `EN_RUTA`, `ENTREGADO`, `RECHAZADO`, `NO_ENTREGADO`, `DEVUELTO`. Incluye `agencia`, `reasignado` e `id_corte` (corte que pagó la entrega; nulo mientras no se liquide).
5. **`bitacora_movimientos`**: Garantiza la trazabilidad total. Guarda el estado previo, estado nuevo, fecha/hora, el usuario que realizó el cambio y `id_repartidor` (quién tenía el paquete en ese momento, base para atribuir rechazos).
6. **`cortes_caja`**: Consolida los cortes de liquidación por repartidor, con desglose de entregados, tarifa, bonos, descuentos y total neto liquidado. Restricción `UNIQUE(id_repartidor, fecha_corte)`.
7. **`sesiones`**: Sesiones activas; guarda el SHA-256 del token (nunca el token), el usuario y la expiración (8 horas).

---

## 8. ESPECIFICACIÓN EXHAUSTIVA DE LA API REST

Contrato completo en `API.md`. Autenticación: `Authorization: Bearer <token>`. Roles: ADMIN, OPERADOR, REPARTIDOR. Errores: `{ok:false, mensaje}`; códigos 400, 401, 403 (incluye `CAMBIAR_PASSWORD`), 404, 408, 409, 413, 422 (repartidor sin asistencia), 429.

| Método | Endpoint | Roles | Descripción |
| :--- | :--- | :--- | :--- |
| GET | `/api/health` | Público | Estado del servicio |
| POST | `/api/auth/login` | Público | Identificador (correo o matrícula) y contraseña; devuelve token y usuario |
| GET | `/api/auth/perfil` | Todos | Datos del usuario en sesión |
| POST | `/api/auth/logout` | Todos | Cierra la sesión |
| POST | `/api/auth/cambiar-password` | Todos | Cambio de contraseña propia (a los 5 fallos, 429) |
| GET | `/api/paquetes` | Todos | Listado con filtros; el repartidor solo ve los suyos |
| POST | `/api/paquetes` | ADMIN, OPERADOR | Alta individual (guía única, 409 si se repite) |
| POST | `/api/paquetes/lote` | ADMIN, OPERADOR | Recepción por lote (1 a 500) por agencia |
| GET | `/api/paquetes/:id/historial` | Todos | Bitácora de movimientos; `:id` es id o guía |
| PATCH | `/api/paquetes/:id/asignar` | ADMIN, OPERADOR | Asigna desde EN_BODEGA/ASIGNADO; exige asistencia de hoy (422) |
| PATCH | `/api/paquetes/:id/reasignar` | ADMIN, OPERADOR | Reasigna desde RECHAZADO, NO_ENTREGADO o EN_BODEGA |
| PATCH | `/api/paquetes/:id/rechazar` | Todos | Rechazo con motivo (mínimo 5 caracteres) |
| PATCH | `/api/paquetes/:id/estatus` | Todos | Cambio de estado según matriz de transiciones y permisos |
| GET | `/api/bodega/rechazados` | ADMIN, OPERADOR | Paquetes en bodega o rechazados pendientes |
| GET | `/api/agencias/resumen` | ADMIN, OPERADOR | Totales por agencia |
| GET / POST | `/api/asistencia` | ADMIN, OPERADOR | Consulta y registro (alta o actualización por usuario y fecha) |
| GET | `/api/usuarios/repartidores-activos` | ADMIN, OPERADOR | Repartidores con asistencia de hoy y carga |
| GET / POST | `/api/usuarios` | ADMIN | Listado y alta (solo OPERADOR o REPARTIDOR; nace con cambio de contraseña obligatorio) |
| PUT | `/api/usuarios/:id` | ADMIN | Edición parcial (nombre, correo, teléfono, tarifa, agencia) |
| PATCH | `/api/usuarios/:id/estado` | ADMIN | Activar o desactivar (cierra sus sesiones) |
| POST | `/api/usuarios/:id/restablecer-password` | ADMIN | Contraseña temporal; fuerza cambio y cierra sesiones |
| GET | `/api/cortes/calcular-preliminar` | ADMIN, REPARTIDOR | Cálculo previo (el repartidor, solo el propio) |
| GET | `/api/cortes/pendientes` | ADMIN | Repartidores con pagos pendientes en una fecha |
| POST | `/api/cortes` | ADMIN | Liquida a un repartidor (bono, descuento y observación opcionales) |
| POST | `/api/cortes/liquidar-todo` | ADMIN | Liquida atómicamente a todos los pendientes sin bono ni descuento |
| GET | `/api/cortes` | ADMIN | Historial de cortes |
| GET | `/api/nomina/semanal` | ADMIN, REPARTIDOR | Nómina semanal día por día (el repartidor, solo la propia) |
| GET | `/api/dashboard/metricas` | ADMIN | Métricas, rendimiento por repartidor, últimos 6 meses y finanzas |

Transiciones de estado: ASIGNADO a EN_RUTA; ASIGNADO o EN_RUTA a ENTREGADO, RECHAZADO o NO_ENTREGADO; RECHAZADO o NO_ENTREGADO a EN_BODEGA (solo personal); EN_BODEGA, RECHAZADO o NO_ENTREGADO a DEVUELTO (solo personal); ENTREGADO a EN_RUTA (solo ADMIN, con motivo, si aún no está en un corte). Cualquier otra combinación responde 409.

---

## 9. DESCRIPCIÓN DE MÓDULOS E INTERFACES DESARROLLADAS

### 9.1 Módulo de Autenticación
* Ingreso con "Correo o matrícula de empleado" y "Contraseña". No hay autorregistro ni credenciales publicadas en la pantalla.
* Con la base vacía, el sistema crea solo el administrador `ADM-001` (`admin@bdo.com.mx`). Su contraseña sale de la variable de entorno `ADMIN_PASSWORD` o, si no existe, se genera al azar y se muestra una sola vez en la consola del servidor. El primer inicio de sesión obliga a cambiarla.
* El modo `python server.py --demo` (solo con la tabla de usuarios vacía) carga datos de demostración con tres roles (administrador, operador y tres repartidores) para pruebas y capacitación; no debe usarse en producción.
* La sesión caduca a las 8 horas, y se cierra si el usuario es desactivado o su contraseña restablecida.

### 9.2 Módulo Financiero y Corte de Nómina General (Supervisión)
* **Tarjetas KPI:** Entregas del mes, Nómina liquidada en el mes, Pendiente por liquidar, Tarifa promedio por paquete y Repartidores activos.
* **Gráficas (Chart.js):** nómina liquidada y entregas por mes (últimos 6 meses) y distribución de paquetes por estado. La efectividad se calcula con los datos reales del día; no hay cifras fijas.
* **Pagos a repartidores:** tabla por fecha de corte con filtros `Todos`, `Pendientes`, `Con rechazos` y `Pagados`. Permite "Liquidar" individualmente (con bono o descuento y observación obligatoria) o "Liquidar todo pendiente" (sin bonos ni descuentos). Historial de cortes con exportación a CSV.

### 9.3 Módulo de Registro de Guías Mercado Libre
* Campo de guía con Enter para captura continua; sirve un lector de código de barras que emule teclado (no probado con lector físico).
* Tono sintético (Web Audio API) al confirmar el ingreso.
* Asignación inmediata opcional a un repartidor con asistencia de hoy.

### 9.4 Módulo de Inventario y Trazabilidad
* Tabla con búsqueda y filtros por agencia y estado, exportable a CSV.
* Cada fila permite asignar, rechazar, devolver, revertir entrega (solo administrador) y abrir el historial (bitácora) del paquete.

### 9.5 Módulo de Recepción por Agencias (Biker, Juquila y BDO)
La estación consolida paquetes de 3 agencias operativas: **Biker** (rutas rápidas urbanas en motocicleta), **Juquila** (rutas foráneas, p. ej. Chalco) y **BDO** (rutas locales de Zoquiapan e Ixtapaluca Centro). Hay dos modalidades de ingreso:
* **Recepción por lote:** el usuario indica agencia, cantidad (1 a 500) y zona, y opcionalmente un repartidor; el sistema genera guías secuenciales (por ejemplo "hoy llegaron 34 paquetes de Juquila").
* **Ingreso individual:** captura guía, etiqueta de ruta, destinatario, dirección, C.P. y zona, tomando como modelo la etiqueta de Mercado Libre (hub SMX2).

### 9.6 Módulo de Bodega Central y Reasignación de Rechazos
Un paquete rechazado o no entregado regresa físicamente a bodega y aparece en "Bodega y reasignación" con su motivo. Desde ahí el administrador u operador puede **Reasignar** a otro repartidor para un segundo intento (se marca como reasignado), **Regresar a bodega** (quita el repartidor previo) o **Devolver** el paquete (estado final `DEVUELTO`, con motivo).

### 9.7 Alta y Gestión de Personal (solo Administrador)
Desde "Cuentas y personal" el administrador da de alta operadores y repartidores (matrícula, nombre, correo, teléfono, agencia y tarifa por paquete mayor a cero), edita datos, activa o desactiva cuentas (no puede desactivarse a sí mismo ni a un repartidor con paquetes asignados o en ruta) y restablece contraseñas temporales. Toda cuenta nueva o restablecida debe cambiar su contraseña al iniciar sesión.

---

## 10. PORTAL DEL REPARTIDOR Y CÁLCULO DE NÓMINA

El módulo "Nómina y cobro" permite al repartidor consultar sus propios números; el administrador puede elegir a cualquier repartidor.

### 10.1 Tarjetas informativas
1. **Cobro del día:** $\text{Entregados hoy} \times \text{Tarifa}$.
2. **Acumulado de la semana** (lunes a sábado; el domingo solo si hubo actividad).
3. **Efectividad:** $\frac{\text{Entregados}}{\text{Asignados}} \times 100\%$ con un decimal (0 si no hay asignados). Insignias: "Nivel excelente" (90% o más), "Nivel bueno" (70% o más) y "Por mejorar".
4. **Total de paquetes entregados.**

### 10.2 Reglas de cálculo
* **Entregas:** se atribuyen por la fecha de `fecha_entrega` y por el repartidor que las entregó.
* **Rechazados del día:** paquetes distintos con movimiento RECHAZADO o NO_ENTREGADO ese día con ese repartidor, aunque luego se reasignen a otro (el rechazo queda atribuido al repartidor original).
* **Asignados del día:** entregados + rechazados (sin contar dos veces lo que él mismo entregó ese día) + (solo hoy) sus paquetes actuales ASIGNADO o EN_RUTA.
* **Corte (liquidación):** un corte de (repartidor, fecha) paga **una sola vez** todas las entregas sin corte con fecha de entrega menor o igual a la fecha del corte, y las marca con `id_corte`. Una entrega tardía posterior a un corte se paga en el siguiente. No se puede crear dos veces el corte del mismo repartidor y fecha (409). Importes, conteos y tarifa los calcula el servidor; bono y descuento exigen observación y el descuento no puede superar subtotal más bono.
* **Tarifa:** lo ya pagado conserva la tarifa de su corte; lo pendiente usa la tarifa vigente del repartidor.
* **Neto semanal:** pagado + bonos - descuentos, con bonos y descuentos de los cortes cuya fecha cae en la semana.

### 10.3 Desglose semanal y recibo
La tabla "Desglose de la semana (día por día)" muestra por día: asignados, entregados, rechazados, efectividad, tarifa, paga y estado (`Liquidado`, `Por liquidar`, `Sin entregas`, `Futuro`). El botón "Imprimir recibo semanal" genera un recibo con folio, desglose y espacios de firma del repartidor y de autorización, para impresión desde el navegador. No tiene validez fiscal.

---

## 11. MANUAL TÉCNICO DE INSTALACIÓN Y PUESTA EN MARCHA

### 11.1 Requisitos
* Windows 10/11 (también funciona en Linux o macOS con Python).
* Python 3.10 o superior (el servidor usa solo la biblioteca estándar; no hay dependencias que instalar).
* Navegador moderno con acceso a internet para las bibliotecas de interfaz desde CDN (Tailwind CSS, Chart.js, FontAwesome).

### 11.2 Puesta en marcha
En Windows, doble clic en `iniciar_sistema.bat`, o desde consola en la carpeta del proyecto:
```powershell
python server.py            # base vacía: crea solo al administrador ADM-001
python server.py --demo     # solo base vacía: carga datos de demostración
```
Se abre `http://localhost:5000`. Variables de entorno: `LOGISTICA_DB` (ruta de la base), `PORT` (por defecto 5000), `HOST` (por defecto todas las interfaces) y `ADMIN_PASSWORD` (contraseña inicial del administrador, mínimo 8 caracteres).

### 11.3 Seguridad de red
El servidor usa HTTP sin cifrado y por omisión escucha en todas las interfaces. Debe usarse solo en una red local de confianza o detrás de un proxy inverso con HTTPS. Se recomienda `HOST=127.0.0.1` si se usará en un solo equipo.

### 11.4 Respaldo y restauración
* Respaldo: `respaldar.bat` (o `python respaldar.py`) crea `respaldos/logistica-AAAAMMDD-HHMMSS.db` con una copia en línea verificada por `PRAGMA integrity_check`; conserva los 30 más recientes. `respaldar.bat` incluye la instrucción `schtasks` para programarlo a diario.
* Restauración: detener el servidor, copiar el respaldo sobre `logistica.db`, borrar `logistica.db-wal` y `logistica.db-shm` si existen, y reiniciar.

### 11.5 Control de versiones
El repositorio no versiona `logistica.db`, `respaldos/` ni archivos `.env` (véase `.gitignore` y `GUIA_GITHUB_COLABORACION.md`). El contrato de la API está en `API.md` y la guía de uso por rol en `MANUAL_USUARIO.md`.

---

## 12. PRUEBAS Y RESULTADOS OBTENIDOS

Esta sección distingue lo verificado de lo pendiente. No se incluyen resultados de pruebas con el personal de la empresa porque no se han realizado.

### 12.1 Pruebas automatizadas (verificadas)
Se ejecutó `python -m unittest` en la carpeta del proyecto (archivos `test_server.py` y `test_respaldar.py`): **80 pruebas, todas exitosas** (OK). Las pruebas levantan el servidor sobre una base temporal y cubren, entre otras cosas, autenticación y cambio forzado de contraseña, permisos por rol, aislamiento de datos entre repartidores, transiciones de estado, duplicidad de guías, asistencia requerida para asignar, reglas de nómina (pago único, entregas tardías al siguiente corte, rechazos atribuidos al repartidor original), atomicidad de escrituras, validación de entradas y respaldo con verificación de integridad.

### 12.2 Pruebas en navegador por rol (con datos de demostración)
Se probó la interfaz en navegador con la base de demostración (`--demo`) iniciando sesión como administrador, operador y repartidor, verificando que cada rol ve solo sus módulos y que el flujo asistencia, recepción, asignación, ruta, rechazo, bodega y corte funciona. Estas pruebas las realizó el equipo de desarrollo; no son pruebas de aceptación.

### 12.3 Rendimiento (medido)
Con 5,000 paquetes en una base de prueba: listado de paquetes 73–107 ms, dashboard 30–43 ms y nómina 18–23 ms, por debajo del objetivo de 300 ms (RNF-02). Medición en el equipo de desarrollo, sin usuarios concurrentes reales.

### 12.4 Pruebas de aceptación con el personal de la empresa (pendientes)
No se han realizado. La siguiente tabla queda vacía para registrarlas; solo debe llenarse con resultados reales.

| Caso de prueba | Responsable | Fecha | Resultado | Firma |
| :--- | :--- | :--- | :--- | :--- |
|  |  |  |  |  |
|  |  |  |  |  |
|  |  |  |  |  |
|  |  |  |  |  |

---

## 13. CONCLUSIONES Y TRABAJO FUTURO

### Conclusiones
* Se desarrolló un sistema web funcional (servidor Python con SQLite y frontend web) que cubre el flujo de asistencia, recepción de guías, asignación, ruta, rechazos, bodega y corte de nómina, con tres roles y una bitácora de cada movimiento.
* El diseño evita pagos duplicados (cada entrega se paga una sola vez) y permite al repartidor consultar su cobro, efectividad y desglose semanal.
* La suite automatizada (80 pruebas) y las mediciones de rendimiento con 5,000 paquetes respaldan el comportamiento descrito; la aceptación por parte del personal de BDO y la operación en producción **están pendientes**.

### Pendientes y limitaciones
* Pruebas de aceptación con el personal de la empresa (sección 12.4) y ajustes que resulten de ellas.
* Cifrado en tránsito: el servidor usa HTTP; para uso en red se requiere un proxy inverso con HTTPS.
* Dependencia de internet para las bibliotecas de interfaz (CDN); no hay modo sin conexión.
* Probar con un lector de código de barras físico.
* Rotar secretos que hayan quedado en el historial de Git antes de publicar el repositorio (véase la guía de GitHub).
* La carpeta `backend/` (Node.js/MySQL) es una referencia sin terminar; debe completarse o retirarse antes de la entrega final.
* Un solo administrador y sin recuperación automática de contraseña: el restablecimiento lo hace el administrador.

### Trabajo futuro
* Aplicación móvil con geolocalización para repartidores en ruta.
* Integración con la API de Mercado Libre Envíos / Fulfillment.
* Optimización de rutas de entrega.

---

## 14. REFERENCIAS BIBLIOGRÁFICAS

* **AMVO (Asociación Mexicana de Venta Online).** (2026). *Estudio de Venta Online en México 2026*. Recuperado de: https://www.amvo.org.mx/estudios/
* **Elmasri, R., & Navathe, S. B.** (2016). *Fundamentals of Database Systems* (7ma ed.). Pearson.
* **Pressman, R. S., & Maxim, B. R.** (2020). *Ingeniería del Software: Un Enfoque Práctico* (9na ed.). McGraw-Hill Education.
* **Sommerville, I.** (2016). *Software Engineering* (10ma ed.). Pearson.
* **Chart.js Documentation.** (2026). *Open source HTML5 Charts for modern web applications*. Recuperado de: https://www.chartjs.org/docs/
* **Mozilla Developer Network (MDN).** (2026). *Web Audio API: Synthesizing Audio and Oscillators*. Recuperado de: https://developer.mozilla.org/
