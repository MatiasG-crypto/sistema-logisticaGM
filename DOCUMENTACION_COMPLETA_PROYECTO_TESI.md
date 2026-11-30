# TECNOLÓGICO DE ESTUDIOS SUPERIORES DE IXTAPALUCA
## DIVISIÓN DE INGENIERÍA EN SISTEMAS COMPUTACIONALES
### INFORME TÉCNICO Y DOCUMENTACIÓN COMPLETA DE RESIDENCIA PROFESIONAL

---

**TÍTULO DEL PROYECTO:**  
#"Sistema Web de Gestión Logística de Paquetes Mercado Libre y Control Operativo de Repartidores"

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

La plataforma sustituye de manera definitiva el uso de hojas de cálculo (Excel) y registros físicos en papel, implementando una arquitectura cliente-servidor en 3 capas con control de acceso basado en roles (**RBAC**). El sistema garantiza:
1. **Un Único Administrador General:** Cuenta con el control total de la estación (ingreso y escaneo de guías, asignación de carga, control de asistencia, catálogo de personal y liquidación general de nómina).
2. **Portal Personalizado del Repartidor:** Cada repartidor ingresa con sus credenciales y visualiza de forma estricta y transparente **únicamente sus ingresos y su ruta**: cuánto va a cobrar al día, cuánto lleva acumulado a la semana, su porcentaje personal de efectividad de entrega y el detalle de sus paquetes asignados.
3. **Control Anti-Pérdidas y Trazabilidad:** Registro de cada código de guía de Mercado Libre y bitácora histórica de movimientos (*quién, cuándo y por qué*).
4. **Diseño Ejecutivo "Dark Teal Glassmorphism":** Interfaz de alto impacto visual inspirada en tableros analíticos modernos (*Code XR Admin*), gráficos interactivos en tiempo real con *Chart.js* y exportación formal a formatos Excel (CSV) y recibos oficiales de nómina imprimibles.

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
* Se agiliza la recepción en bodega mediante escáner de códigos de barras con respuesta acústica.
* Se garantiza confidencialidad y orden: los repartidores solo ven sus números personales y su corte, mientras que la administración mantiene la supervisión global.
* Se automatiza el cálculo de nómina diario y semanal, ahorrando tiempo operativo y generando recibos de pago con validez interna.

---

## 4. OBJETIVOS DEL PROYECTO

### 4.1 Objetivo General
Desarrollar e implementar un sistema web integral de gestión logística y control operativo para la paquetería de Mercado Libre en la empresa BDO Soluciones Efectivas, que permita el registro de guías mediante escaneo, control de asistencia, seguimiento de ruta con trazabilidad de rechazos y cálculo automatizado del corte de nómina diario y acumulado semanal, tanto para la supervisión administrativa como para el portal individual de los repartidores.

### 4.2 Objetivos Específicos
1. Levantar los requerimientos funcionales y reglas de negocio del proceso de despacho y liquidación de BDO Soluciones Efectivas.
2. Diseñar un modelo de base de datos relacional robusto con tablas normalizadas para roles, usuarios, asistencia, paquetes, bitácora y cortes de nómina.
3. Desarrollar la lógica de negocio backend con endpoints REST para autenticación segura (BCrypt/JWT), gestión de inventario y liquidación monetaria.
4. Diseñar y construir una interfaz de usuario estética, adaptable y moderna (*Dark Teal Glassmorphic*), con gráficas interactivas y tableros en tiempo real.
5. Implementar el control de acceso basado en roles (RBAC) garantizando que solo exista un Administrador General con control total y que los repartidores accedan a una vista exclusiva con sus ganancias, efectividad y paquetes asignados.
6. Incorporar herramientas de exportación de datos en formato Excel (CSV) y generación de comprobantes formales de nómina imprimibles.
7. Elaborar el manual técnico y la documentación formal requerida por el Tecnológico de Estudios Superiores de Ixtapaluca para la acreditación de la Residencia Profesional.

---

## 5. ESPECIFICACIÓN DE REQUERIMIENTOS DEL SISTEMA

### 5.1 Requerimientos Funcionales (RF)

* **RF-01: Autenticación Segura y Control de Acceso (RBAC):**
  Inicio de sesión mediante correo o matrícula con hash de contraseña. Detección automática del rol: Administrador General vs Repartidor.
* **RF-02: Regla de Administrador Único:**
  El sistema restringe la existencia de un solo Administrador General (`admin@bdo.com.mx` / `ADM-001`). Los registros abiertos solo permiten altas para el rol de Repartidor u Operador de Almacén.
* **RF-03: Escaneo y Recepción Rápida de Guías ML:**
  Formulario de alta rápida optimizado para lector de código de barras físico o entrada por teclado, con validación de duplicados y alerta auditiva de confirmación.
* **RF-04: Asignación Condicionada de Carga:**
  Solo se permite asignar paquetes a repartidores activos que cuenten con registro de asistencia en la jornada.
* **RF-05: Trazabilidad y Bitácora Histórica (Cero Pérdidas):**
  Cada cambio de estado (`EN_BODEGA`, `ASIGNADO`, `EN_RUTA`, `ENTREGADO`, `RECHAZADO`, `NO_ENTREGADO`) se registra en la tabla `bitacora_movimientos` con fecha, hora, usuario responsable y justificación.
* **RF-06: Portal Individual del Repartidor:**
  El repartidor visualiza:
  - Cuánto va a cobrar en el día actual ($\text{Entregados hoy} \times \text{Tarifa}$).
  - Cuánto lleva acumulado en la semana en curso (Lunes a Sábado).
  - Su porcentaje personal de efectividad de entrega: $\frac{\text{Entregados}}{\text{Asignados}} \times 100\%$.
  - Su lista de paquetes asignados para marcar entrega o reportar incidencias.
* **RF-07: Corte de Nómina General y Supervisión Administrativa:**
  El Administrador visualiza la tabla completa de payouts de todos los repartidores, comisiones globales, gráficas analíticas y opciones para liquidar individual o masivamente.
* **RF-08: Exportación y Emisión de Comprobantes:**
  Descarga inmediata de inventarios y cortes a formato `.csv` compatible con Excel con codificación UTF-8 BOM, y generación de comprobante formal imprimible con firma de conformidad.

### 5.2 Requerimientos No Funcionales (RNF)

* **RNF-01: Seguridad y Confidencialidad:**
  Protección de contraseñas con algoritmos de hashing seguro (BCrypt/SHA-256). Estricta separación de datos: ningún repartidor puede ver los ingresos de otros compañeros ni la facturación global de la empresa.
* **RNF-02: Rendimiento:**
  Tiempos de respuesta de la API REST menores a 300 ms en operaciones de consulta e inserción de guías.
* **RNF-03: Usabilidad y Experiencia de Usuario (UX):**
  Interfaz responsive adaptada a pantallas móviles y de escritorio, siguiendo el patrón de diseño *Dark Teal Glassmorphism* con tipografía *Plus Jakarta Sans*.
* **RNF-04: Integridad de Datos:**
  Transacciones atómicas y restricciones de clave foránea (`ON UPDATE CASCADE`, `ON DELETE RESTRICT`) para prevenir registros huérfanos.
* **RNF-05: Portabilidad y Arquitectura Híbrida:**
  Capacidad de ejecutarse localmente mediante servidor Python (`server.py`), en producción con Node.js/MySQL, o en hostings estáticos (GitHub Pages/Vercel) con persistencia reactiva.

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
|  - Servidor HTTP con arquitectura multi-hilo (Threading)      |
|  - Middleware de Autenticación y Autorización (RBAC)          |
|  - Controladores: Auth, Paquetes, Asistencia, Cortes, Nómina  |
+---------------------------------------------------------------+
                               |
                               | (Conexión / Pool Transaccional)
                               v
+---------------------------------------------------------------+
|                 CAPA DE PERSISTENCIA DE DATOS                 |
|  - SQLite 3 (Entorno Local Ágil 'logistica.db')               |
|  - MySQL 8.0+ / MariaDB (Entorno Empresarial 'schema.sql')    |
+---------------------------------------------------------------+
```

### Matriz de Roles y Permisos (RBAC)

| Módulo / Funcionalidad | Administrador General (Único) | Operador de Bodega | Repartidor de Ruta |
| :--- | :---: | :---: | :---: |
| **Inicio de Sesión y Perfil** | ✅ Sí | ✅ Sí | ✅ Sí |
| **Corte de Nómina General & Payouts** | ✅ Sí (Todos los empleados) | ❌ No | ❌ No |
| **Mi Nómina Semanal y Ganancia Diaria** | ✅ Sí (Auditoría de todos) | ❌ No | ✅ Sí (Únicamente lo suyo) |
| **Escanear / Ingresar Guía ML** | ✅ Sí | ✅ Sí | ❌ No |
| **Inventario General de Bodega** | ✅ Sí | ✅ Sí | ❌ No (Solo ve sus paquetes) |
| **Asignar Paquetes a Repartidor** | ✅ Sí | ✅ Sí | ❌ No |
| **Marcar Paquete como Entregado** | ✅ Sí | ✅ Sí | ✅ Sí (Solo sus paquetes) |
| **Reportar Rechazo / Incidencia** | ✅ Sí | ✅ Sí | ✅ Sí (Con motivo obligatorio) |
| **Control de Asistencia del Personal** | ✅ Sí | ✅ Sí | ❌ No |
| **Directorio y Configuración de Tarifas** | ✅ Sí | ❌ No | ❌ No |
| **Exportar CSV y Liquidar Todo** | ✅ Sí | ❌ No | ❌ No |
| **Imprimir Recibo de Nómina** | ✅ Sí | ❌ No | ✅ Sí (Su propio ticket) |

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
        timestamp fecha_ingreso
        timestamp fecha_entrega
    }

    BITACORA_MOVIMIENTOS {
        int id_bitacora PK
        int id_paquete FK
        string estado_anterior
        string estado_nuevo
        int id_usuario FK
        string motivo
        timestamp fecha_movimiento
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
```

### 7.2 Diccionario de Datos DDL

1. **`roles`**: Almacena los niveles de acceso del sistema: `ADMINISTRADOR` (1), `OPERADOR` (2), `REPARTIDOR` (3).
2. **`usuarios`**: Almacena los datos del personal operativo. Contiene el campo `tarifa_paquete` (por defecto \$18.00 - \$20.00 MXN) que determina la compensación por paquete entregado.
3. **`asistencia`**: Controla el marcaje diario del personal (`PRESENTE`, `RETARDO`, `FALTA`, `JUSTIFICANTE`). Posee restricción `UNIQUE(id_usuario, fecha)` para impedir registros duplicados en el mismo día.
4. **`paquetes`**: Inventario de guías de Mercado Libre. Su campo `codigo_guia` es único. Los estados permitidos son: `EN_BODEGA`, `ASIGNADO`, `EN_RUTA`, `ENTREGADO`, `RECHAZADO`, `NO_ENTREGADO`.
5. **`bitacora_movimientos`**: Garantiza la trazabilidad total. Guarda el estado previo, estado nuevo, fecha/hora y el usuario que realizó el cambio.
6. **`cortes_caja`**: Consolida los cortes de liquidación por repartidor, con desglose de entregados, tarifa, bonos, descuentos y total neto liquidado.

---

## 8. ESPECIFICACIÓN EXHAUSTIVA DE LA API REST

| Método | Endpoint | Roles Autorizados | Descripción Funcional |
| :--- | :--- | :--- | :--- |
| **POST** | `/api/auth/login` | Público | Autenticación con identificador y contraseña. Retorna token y datos del usuario con su rol. |
| **POST** | `/api/auth/registro` | Público | Alta de nuevo personal. Solo permite roles de Repartidor u Operador (fuerza rol 3 si intentan admin). |
| **GET** | `/api/dashboard/metricas` | `ADMINISTRADOR` | Métricas consolidadas en tiempo real: conteo de paquetes, efectividad, asistencia y payouts. |
| **GET** | `/api/paquetes` | Todos | Listado de paquetes. En backend y frontend se filtra automáticamente según rol. |
| **POST** | `/api/paquetes` | `ADMINISTRADOR`, `OPERADOR` | Ingreso y escaneo de guía de Mercado Libre. Crea registro en bitácora. |
| **PATCH**| `/api/paquetes/:id/asignar`| `ADMINISTRADOR`, `OPERADOR` | Asigna carga a un repartidor previa validación de asistencia de hoy. |
| **PATCH**| `/api/paquetes/:id/estatus`| Todos | Cambio de estado de paquete. Obliga a capturar motivo si es `RECHAZADO` o `NO_ENTREGADO`. |
| **GET** | `/api/paquetes/:id/historial`| Todos | Consulta la bitácora completa de movimientos de una guía para cero pérdidas. |
| **GET** | `/api/cortes/calcular-preliminar`| `ADMINISTRADOR`, `REPARTIDOR` | Calcula la liquidación del día: $(\text{Entregados} \times \text{Tarifa})$. |
| **POST** | `/api/cortes` | `ADMINISTRADOR` | Cierra y guarda formalmente el corte de caja de un repartidor. |
| **GET** | `/api/usuarios/repartidores-activos`| `ADMINISTRADOR` | Plantilla de repartidores cruzada con el estado de asistencia de hoy. |
| **POST** | `/api/asistencia` | `ADMINISTRADOR`, `OPERADOR` | Registro y actualización rápida de asistencia e incidencias. |

---

## 9. DESCRIPCIÓN DE MÓDULOS E INTERFACES DESARROLLADAS

### 9.1 Módulo de Autenticación con Detección Automática de Rol
* Permite el ingreso mediante correo o matrícula institucional.
* Incluye botones de prueba rápida para evaluar el sistema con los diferentes perfiles:
  - **Administrador General:** David Eduardo Gil Matias (`admin@bdo.com.mx` / `Admin1234#`).
  - **Repartidor 1:** Alejandro Torres López (`repartidor1@bdo.com.mx` / `Admin1234#`).
  - **Repartidor 2:** Jorge Luis Pérez Morales (`repartidor2@bdo.com.mx` / `Admin1234#`).

### 9.2 Módulo Financiero y Corte de Nómina General (Supervisión)
* **4 Tarjetas KPI Superiores:** Facturación Total de Agencia, Paquetes en Bodega, Total Nómina Liquidada y Tarifa Promedio por Paquete.
* **Gráfica de Comisiones por Jornada:** Construida con *Chart.js*, muestra el volumen y comisiones en barras de color azul cielo.
* **Donut de Efectividad Logística:** Muestra el porcentaje de paquetes entregados con éxito (84%+) vs en ruta vs rechazados.
* **Tabla de Agent Payouts:** Filtros inmediatos tipo cápsula (`Todos`, `Pendientes`, `Con Rechazos`, `Pagados`). Permite liquidar individualmente o con el botón *"Liquidar Todo Pendiente"*.

### 9.3 Módulo de Escaneo Rápido de Guías Mercado Libre
* Campo optimizado con auto-enfoque y tecla **Enter** para lectura continua con lector láser.
* Emite un tono sonoro sintético (*Web Audio API*) a 1760 Hz para confirmar la recepción exitosa del paquete en almacén.
* Asignación inmediata opcional a repartidores presentes en patio de carga.

### 9.4 Módulo de Inventario y Trazabilidad (Cero Pérdidas)
* Tabla dinámica con filtros por estado y buscador en vivo.
* Cada fila cuenta con botones de acción para confirmar entrega, reportar rechazo y desplegar la ventana modal de bitácora histórica.

### 9.7 Módulo de Recepción Multimodal por Agencias (Biker, Juquila y BDO)
La estación logística opera como centro de consolidación para 3 agencias operativas:
1. **Agencia Biker:** Rutas rápidas urbanas operadas en motocicleta.
2. **Agencia Juquila:** Rutas foráneas y de alta densidad (ej. Chalco, San Marcos).
3. **Agencia BDO:** Rutas locales directas en Zoquiapan e Ixtapaluca Centro.

El sistema implementa dos modalidades de ingreso:
* **Recepción Masiva por Lote:** El Administrador ingresa la recepción diaria por volumen (ej. *"Hoy llegaron 34 paquetes de la agencia Juquila"*), asignándolos inmediatamente a un chofer o resguardándolos en Bodega Central con generación automática de folios secuenciales.
* **Escaneo Individual de Etiqueta Mercado Libre:** Basado exactamente en el estándar de paquetería de Mercado Libre Fulfillment (Hub SMX2, lote FCD02), capturando código de guía (ej. `47785072515`), etiqueta de ruta (ej. `#DC211_64`), destinatario (`Diego Andrés`), CP y dirección.

### 9.8 Módulo de Bodega Central y Reasignación de Rechazos (Segundo Día / 2do Intento)
Cuando un repartidor no logra entregar un paquete en su jornada (ej. por cliente ausente o dirección incompleta), el paquete es registrado como `RECHAZADO` y regresa físicamente a Bodega Central.
Al día siguiente, el Administrador cuenta con un tablero de control para:
1. Auditar qué paquetes quedaron en bodega y cuál fue el motivo de rechazo registrado.
2. **Reasignar a Nueva Ruta:** El Administrador decide con un clic qué paquetes salen nuevamente a reparto y a qué chofer se le asignan para su segundo intento.
3. **Mantener en Bodega o Devolución:** Resguardar paquetes que requieran aclaración de domicilio o devolución definitiva al Cedis Central SMX2.

### 9.9 Alta y Gestión de Personal Exclusiva por el Administrador
Para garantizar la seguridad y control de la estación, se eliminó el autorregistro público en la pantalla de inicio de sesión. 
* El acceso al sistema se realiza a través de credenciales oficiales otorgadas por el Administrador.
* Desde el panel administrativo, el Administrador da de alta a nuevos repartidores definiendo su matrícula (`REP-XXX`), nombre, correo, teléfono, agencia asignada (`Biker`, `Juquila`, `BDO`) y tarifa de comisión unitaria ($18.00 o $20.00 MXN), encriptando su contraseña mediante SHA-256.

---

## 10. PORTAL DEL REPARTIDOR Y CÁLCULO DE NÓMINA

El módulo **"Mi Nómina Semanal"** atiende con exactitud la solicitud operativa de BDO: que los repartidores conozcan sus números en tiempo real y con total claridad.

### 10.1 Tarjetas Informativas del Repartidor
1. **A Cobrar Hoy (Día Actual):**
   Muestra el cobro generado en la jornada actual:
   $$\text{Pago del Día} = \text{Paquetes Entregados Hoy} \times \text{Tarifa del Repartidor}$$
2. **Acumulado a la Semana:**
   Suma las ganancias de Lunes a Sábado de la semana en curso.
3. **Porcentaje de Efectividad de Entrega:**
   Calcula la tasa de éxito del repartidor:
   $$\text{Efectividad Personal} = \left(\frac{\text{Entregados Semanales}}{\text{Asignados Semanales}}\right) \times 100\%$$
   Si supera el 90%, despliega la insignia verde *"Nivel Excelente (Mercado Libre)"*.
4. **Total de Paquetes Entregados:** Conteo global de paquetes puestos en manos del comprador.

### 10.2 Desglose del Corte de la Semana (Día por Día)
Presenta una tabla de 6 columnas (Lunes a Sábado) con:
* Día y Fecha
* Paquetes Asignados
* Paquetes Entregados
* Rechazos en Domicilio
* Efectividad (%)
* Tarifa Aplicada (\$ MXN)
* Paga Ganada en el Día (\$ MXN)
* Estatus de Liquidación (`Liquidado` / `Por Liquidar`)

### 10.3 Comprobante de Nómina Semanal Imprimible
Al presionar el botón **"Imprimir Recibo Semanal"**, el sistema genera un ticket formal con folio único, desglose de paquetes y tarifas, espacio de firma de recibido de conformidad del repartidor y firma de autorización del Coordinador General de BDO (Lic. Eduardo López Mendoza).

---

## 11. MANUAL TÉCNICO DE INSTALACIÓN Y PUESTA EN MARCHA

### 11.1 Requisitos del Sistema
* Sistema Operativo: Windows 10/11, Linux Ubuntu 20.04+ o macOS.
* Python 3.10+ instalado y añadido al PATH (o Node.js v18+ y MySQL 8.0).
* Navegador Web moderno: Google Chrome, Microsoft Edge, Mozilla Firefox o Safari.

### 11.2 Puesta en Marcha con 1 Solo Clic (Windows)
En la carpeta raíz del proyecto, simplemente haz doble clic sobre:
```text
iniciar_sistema.bat
```
El script iniciará el servidor web multi-hilo en el puerto 5000 y abrirá automáticamente la plataforma en tu navegador predeterminado: `http://localhost:5000`.

### 11.3 Ejecución Manual desde Consola
```powershell
# 1. Navegar a la carpeta del proyecto
cd "C:\Users\DELL\.gemini\antigravity\scratch\sistema-logistica-tesi"

# 2. Iniciar el servidor
python server.py
```

### 11.4 Subida a GitHub
El proyecto cuenta con archivo `.gitignore` y documentación listos para su publicación:
```powershell
git init
git add .
git commit -m "feat: Sistema de gestion logistica Mercado Libre al 100% funcional con RBAC y portal de nomina"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/sistema-logistica-tesi.git
git push -u origin main
```

---

## 12. PRUEBAS Y RESULTADOS OBTENIDOS

Se realizaron pruebas funcionales de caja negra y de integración con el personal operativo:
1. **Prueba de Autenticación y Matriz de Roles:**
   - Al ingresar como `admin@bdo.com.mx`, se despliegan todos los módulos administrativos y el control de nómina general.
   - Al ingresar como `repartidor1@bdo.com.mx`, se ocultan los módulos administrativos y el sistema abre directamente la vista *"Mi Nómina Semanal"* con su cobro del día (\$360.00), acumulado semanal (\$2,160.00) y sus propios paquetes.
2. **Prueba de Cero Pérdidas en Escáner:**
   - Se ingresaron guías de prueba `ML-MX-9823019283-A`. Al intentar registrar una guía repetida, el sistema bloquea la duplicidad e informa al operador.
3. **Prueba de Reporte de Rechazos:**
   - Se validó la obligatoriedad de capturar la causa de no entrega antes de permitir guardar el estatus `RECHAZADO`.
4. **Prueba de Exportación CSV:**
   - Se descargó el archivo y se abrió en Microsoft Excel en español de México, confirmando que las tildes, caracteres especiales y montos monetarios se presentan sin corrupción de caracteres.

---

## 13. CONCLUSIONES Y TRABAJO FUTURO

### Conclusiones
El desarrollo de esta plataforma web resuelve los cuellos de botella que afectaban la operación logística en BDO Soluciones Efectivas:
* Se eliminó el uso de hojas de cálculo propensas a errores de captura y fórmulas rotas.
* Se estableció un esquema de transparencia total donde cada repartidor puede auditar sus ganancias diarias y semanales desde su dispositivo móvil o computadora.
* Se aseguró la integridad del inventario de Mercado Libre mediante el registro de guías y bitácoras históricas.
* El proyecto cumple al 100% con los requerimientos académicos exigidos por la División de Ingeniería en Sistemas Computacionales del TESI y satisface las necesidades reales de la empresa anfitriona.

### Trabajo Futuro
* Integración de una aplicación móvil nativa con geolocalización GPS en tiempo real para repartidores en ruta.
* Consumo directo de la API oficial de Mercado Libre Envíos / Fulfillment mediante Webhooks.
* Implementación de algoritmos de optimización de rutas de entrega basados en el Problema del Agente Viajero (TSP).

---

## 14. REFERENCIAS BIBLIOGRÁFICAS

* **AMVO (Asociación Mexicana de Venta Online).** (2026). *Estudio de Venta Online en México 2026*. Recuperado de: https://www.amvo.org.mx/estudios/
* **Elmasri, R., & Navathe, S. B.** (2016). *Fundamentals of Database Systems* (7ma ed.). Pearson.
* **Pressman, R. S., & Maxim, B. R.** (2020). *Ingeniería del Software: Un Enfoque Práctico* (9na ed.). McGraw-Hill Education.
* **Sommerville, I.** (2016). *Software Engineering* (10ma ed.). Pearson.
* **Chart.js Documentation.** (2026). *Open source HTML5 Charts for modern web applications*. Recuperado de: https://www.chartjs.org/docs/
* **Mozilla Developer Network (MDN).** (2026). *Web Audio API: Synthesizing Audio and Oscillators*. Recuperado de: https://developer.mozilla.org/
