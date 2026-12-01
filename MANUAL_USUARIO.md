# Manual de usuario

Sistema de Gestión Logística de Paquetes Mercado Libre, BDO Soluciones Efectivas. Abre `http://localhost:5000` (o la dirección que te indique el administrador) en un navegador con internet.

Roles: **Administrador** (todo), **Operador** (bodega, recepción, asistencia) y **Repartidor** (solo sus paquetes y su nómina). En el menú lateral solo verás los módulos de tu rol.

## 1. Primer inicio (Administrador)
1. Inicia el servidor con `iniciar_sistema.bat`. Con base vacía, la consola muestra el usuario `admin@bdo.com.mx` y una contraseña temporal **que aparece una sola vez** (o la que pusiste en `ADMIN_PASSWORD`). Anótala.
2. En la pantalla de acceso escribe "Correo o matrícula de empleado" (`admin@bdo.com.mx` o `ADM-001`) y "Contraseña".
3. El sistema te obliga a cambiar la contraseña: llena "Contraseña actual", "Contraseña nueva (mínimo 8 caracteres)" y "Confirmar contraseña nueva" y pulsa "Guardar contraseña". Hasta hacerlo no puedes usar nada más (puedes pulsar "Cerrar sesión").
4. Ve a **Cuentas y personal**, pulsa "Dar de alta personal" y crea a los operadores y repartidores: matrícula (por ejemplo `REP-004`), rol, nombre(s), apellidos, correo, teléfono, agencia, "Tarifa por paquete ($ MXN, mayor a 0)" y "Contraseña inicial (mínimo 8)". Entrega esa contraseña a cada persona: la cambiará en su primer inicio.

Para probar con datos de ejemplo: con base vacía, `python server.py --demo` (solo pruebas, no producción).

## 2. Flujo diario
Orden recomendado: asistencia, recepción, asignación, ruta, rechazo, bodega y corte.

### 2.1 Asistencia (Administrador u Operador)
Módulo **Asistencia diaria**. Elige la "Fecha", cambia el estado de cada repartidor (`PRESENTE`, `RETARDO`, `FALTA`, `JUSTIFICANTE`) y pulsa "Guardar" en su fila. **Sin asistencia `PRESENTE` o `RETARDO` hoy no se le pueden asignar paquetes.**

### 2.2 Recepción (Administrador u Operador)
Módulo **Recepción por agencias**.
* **Lote:** "Recepción por lote de agencia": elige "Agencia remitente" (Biker, Juquila o BDO), "Cantidad de paquetes (1 a 500)", zona y, si quieres, "Asignar inmediatamente a repartidor". Pulsa "Ingresar lote de paquetes".
* **Individual:** "Escaneo individual de etiqueta ML": captura "Código de guía / ID ML" (con pistola o teclado), destinatario, dirección, C.P. y agencia; pulsa "Ingresar paquete individual". Una guía repetida se rechaza.

### 2.3 Asignación (Administrador u Operador)
En **Inventario general ML** o **Bodega y reasignación**, pulsa "Asignar" en el paquete (o "Cambiar repartidor" si ya estaba asignado), elige el repartidor y "Confirmar asignación".

### 2.4 Ruta (Repartidor)
Módulo **Mis paquetes en ruta** (solo ves los tuyos).
1. Pulsa "Iniciar ruta" en un paquete asignado.
2. Al entregarlo pulsa "Entregar" y confirma con "Sí, entregado".
3. Si no se pudo entregar, ve al punto siguiente.

### 2.5 Rechazo (Repartidor, Operador o Administrador)
* Desde la ruta: "Rechazar", escribe el motivo (mínimo 5 caracteres) y pulsa "Registrar rechazo".
* O en **Registrar rechazo ML**: captura el código de guía, elige el "Motivo del rechazo" y pulsa "Confirmar rechazo y enviar a Bodega". El motivo es obligatorio y queda en la bitácora a nombre del repartidor que tenía el paquete.

### 2.6 Bodega (Administrador u Operador)
El paquete rechazado vuelve físicamente a bodega y aparece en **Bodega y reasignación** con su motivo. Elige:
* "Reasignar": lo manda a otro repartidor para un segundo intento.
* "A bodega" (confirma "Regresar a bodega"): lo deja en bodega sin repartidor.
* "Devolver": lo marca `DEVUELTO` al remitente (con motivo). Es un estado final.

### 2.7 Corte de nómina (Administrador)
Módulo **Corte general de nómina**, tabla "Pagos a repartidores".
1. Elige la "Fecha del corte" y filtra si quieres (`Todos`, `Pendientes`, `Con rechazos`, `Pagados`).
2. "Liquidar" en la fila de un repartidor: puedes capturar "Bono adicional" y "Descuentos"; si hay alguno, las "Observaciones" son obligatorias. Confirma con "Liquidar corte".
3. "Liquidar todo pendiente" liquida a todos sin bonos ni descuentos. **No se puede deshacer.**
Reglas: cada entrega se paga una sola vez; una entrega registrada después del corte se paga en el siguiente; solo hay un corte por repartidor y fecha. "Exportar cortes (CSV)" descarga el historial en CSV.

### 2.8 Nómina y cobro (Repartidor y Administrador)
Módulo **Nómina y cobro**: ves lo que cobrarás hoy, el acumulado de la semana, tu efectividad y el desglose día por día (`Liquidado`, `Por liquidar`). "Semana actual" regresa a la semana en curso e "Imprimir recibo semanal" genera el recibo. El administrador elige el repartidor en "Repartidor:".

## 3. Otras tareas del Administrador
En **Cuentas y personal**: "Editar", "Desactivar" / "Activar" (cierra sus sesiones; no se puede si el repartidor tiene paquetes asignados o en ruta) y "Restablecer clave" (contraseña temporal; la persona deberá cambiarla). Una entrega ya hecha y aún sin corte puede revertirse con motivo desde el inventario (`Revertir entrega`).

## 4. Errores frecuentes
| Mensaje o situación | Qué significa y qué hacer |
|---|---|
| "Tu sesión expiró o fue cerrada" | La sesión dura 8 horas o se cerró al desactivarte o restablecerte la clave. Vuelve a entrar. |
| Debes cambiar tu contraseña | Cuenta nueva, restablecida o antigua: cámbiala para continuar. |
| Demasiados intentos fallidos | Tras 5 fallos se bloquea temporalmente. Espera unos minutos; si olvidaste la clave, pide al administrador "Restablecer clave". |
| El repartidor no tiene asistencia hoy | Registra `PRESENTE` o `RETARDO` en Asistencia diaria y vuelve a asignar. |
| Transición no permitida / conflicto | El paquete ya cambió de estado (por ejemplo ya estaba entregado). Actualiza la pantalla y revisa el historial. |
| Guía duplicada | Esa guía ya existe; búscala en el inventario. |
| Ya existe un corte para esa fecha / no hay entregas pendientes | Ese repartidor ya fue pagado ese día o no tiene entregas sin pagar. |
| Falta el motivo (mínimo 5 caracteres) | Rechazar, devolver y revertir exigen un motivo. |
| No tienes permiso | Tu rol no puede hacer esa acción. |
| No se ven gráficas ni estilos | El navegador no tiene internet (se cargan desde CDN). |

## 5. Respaldo y restauración (Administrador)
* **Respaldar:** doble clic en `respaldar.bat` (o `python respaldar.py`). Crea un archivo en `respaldos/` con fecha y hora; se conservan los 30 más recientes. Hazlo al cierre de cada jornada o prográmalo (instrucción en el propio `respaldar.bat`).
* **Restaurar:** 1) cierra el servidor; 2) copia el respaldo elegido sobre `logistica.db`; 3) borra `logistica.db-wal` y `logistica.db-shm` si existen; 4) inicia el servidor. Se pierden los movimientos hechos después de ese respaldo.
* Guarda copias de `respaldos/` fuera de la computadora del servidor.

## 6. Seguridad
El sistema usa HTTP sin cifrado: úsalo solo en una red de confianza. No compartas tu contraseña; cierra sesión (icono de salida del encabezado) al terminar.
