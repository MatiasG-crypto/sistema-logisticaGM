# Contrato de la API (fase 2)

Base: mismo origen (`/api/...`), JSON UTF-8. Autenticación: `Authorization: Bearer <token>` (token de `POST /api/auth/login`).
Roles: **ADMIN** (1), **OPERADOR** (2), **REPARTIDOR** (3). Fechas `AAAA-MM-DD` (hora local del servidor), horas `HH:MM[:SS]`. Importes en MXN con 2 decimales.

Toda respuesta tiene `ok` (bool). Los errores son `{"ok": false, "mensaje": "..."}` (a veces con `codigo`).

| Código | Significado |
|---|---|
| 400 | Dato inválido, faltante o fecha mal formada / futura |
| 401 | Sin sesión, token inválido o expirado |
| 403 | Rol sin permiso, o `codigo: "CAMBIAR_PASSWORD"` (debe cambiar contraseña; solo perfil, logout y cambiar-password funcionan) |
| 404 | No existe (un repartidor recibe 404 con paquetes ajenos) |
| 409 | Conflicto de estado: transición ilegal, corte duplicado, nada pendiente, duplicados |
| 408 | Cuerpo anunciado e incompleto (30 s sin datos) |
| 413 | Cuerpo > 1 MB |
| 422 | Repartidor sin asistencia de hoy (PRESENTE o RETARDO) al asignar |
| 429 | Demasiados intentos fallidos (login y cambiar-password) |

Las escrituras son atómicas: ante cualquier error no se guarda nada.

Límites de entrada (400 si se exceden): textos <= 500 caracteres (`busqueda` <= 100), contraseñas 8 a 200, fechas entre 1970 y 2100, enteros <= 2^31 (un decimal con parte fraccionaria, un booleano o NaN/Infinity no son números válidos), tarifas e importes a 2 decimales. Los métodos `DELETE`, `OPTIONS` y `HEAD` sobre `/api/` devuelven 405.

## Autenticación
| Método y ruta | Roles | Cuerpo / respuesta |
|---|---|---|
| `GET /api/health` | público | `{ok, status, ...}` |
| `POST /api/auth/login` | público | `{identificador (email o matrícula), password}` → `{ok, token, usuario}` (400/401/403 cuenta inactiva/429) |
| `GET /api/auth/perfil` | todos | `{ok, usuario}` |
| `POST /api/auth/logout` | todos | `{ok}` |
| `POST /api/auth/cambiar-password` | todos | `{password_actual, password_nueva (>=8)}` → `{ok}`; actual incorrecta = 400 (a los 5 fallos, 429) |

`usuario`: `{id_usuario, matricula_empleado, nombre_completo, email, rol, tarifa_paquete, agencia_asignada, debe_cambiar_password}`.

## Paquetes
Estados: `EN_BODEGA, ASIGNADO, EN_RUTA, ENTREGADO, RECHAZADO, NO_ENTREGADO, DEVUELTO`.

`:id` de `/api/paquetes/:id/...` (se decodifica el porcentaje, así que `%2F` y espacios funcionan): un segmento de solo dígitos sin ceros a la izquierda es `id_paquete` si existe; si no existe, se busca como `codigo_guia` exacta (también en mayúsculas). Si una guía numérica coincide con el id de otro paquete, la ruta resuelve al id; agregue `?por=guia` para forzar la búsqueda por guía. Un repartidor nunca recibe por esa vía un paquete ajeno (404).

| Método y ruta | Roles | Detalle |
|---|---|---|
| `GET /api/paquetes?estado&agencia&id_repartidor&busqueda` | todos | `{ok, total, paquetes[]}`. REPARTIDOR: solo los suyos (filtro forzado). `estado` inválido = 400. `id_corte` solo lo ve ADMIN |
| `GET /api/paquetes/:id/historial` | todos | `{ok, paquete, historial[]}`; `:id` = id o guía. Cada movimiento trae `id_repartidor` (quién lo tenía). Sin datos de nómina |
| `POST /api/paquetes` | ADMIN, OPERADOR | `{codigo_guia (1 a 64 caracteres A-Z 0-9 . _ -, se guarda en mayúsculas; otro carácter = 400), destinatario, direccion_entrega, remitente?, codigo_postal?, zona?, agencia?, id_repartidor?}` → 201 `{id_paquete, guia}`. Con `id_repartidor` nace ASIGNADO (exige asistencia, 422). Guía repetida 409; `agencia` fuera de Biker/Juquila/BDO = 400 (sin `agencia` = BDO) |
| `POST /api/paquetes/lote` | ADMIN, OPERADOR | `{cantidad 1..500, agencia? (inválida = 400), zona?, id_repartidor?}` → 201 `{cantidad, agencia, estado, guia_muestra}` |
| `PATCH /api/paquetes/:id/asignar` | ADMIN, OPERADOR | `{id_repartidor}`. Solo desde EN_BODEGA o ASIGNADO (si no, 409). 422 sin asistencia, 400 repartidor inválido/inactivo |
| `PATCH /api/paquetes/:id/reasignar` | ADMIN, OPERADOR | `{id_repartidor}`. Solo desde RECHAZADO, NO_ENTREGADO o EN_BODEGA (409). `reasignado` +1 solo desde RECHAZADO/NO_ENTREGADO. Mismas validaciones que asignar |
| `PATCH /api/paquetes/:id/rechazar` | todos | `{motivo_incidencia (>=5 car. recortado)}`. Solo desde ASIGNADO o EN_RUTA (409) |
| `PATCH /api/paquetes/:id/estatus` | todos | `{nuevo_estado, motivo_incidencia?}` → `{ok, mensaje}` |

Transiciones de `estatus` (otra combinación = 409; estado desconocido = 400; ASIGNADO nunca por aquí):
- ASIGNADO → EN_RUTA
- ASIGNADO | EN_RUTA → ENTREGADO | RECHAZADO | NO_ENTREGADO
- RECHAZADO | NO_ENTREGADO → EN_BODEGA (ADMIN/OPERADOR; quita `id_repartidor`)
- EN_BODEGA | RECHAZADO | NO_ENTREGADO → DEVUELTO (ADMIN/OPERADOR)
- ENTREGADO → EN_RUTA (solo ADMIN, motivo obligatorio, solo si aún no está en un corte; borra `fecha_entrega`)

`motivo_incidencia` (>=5 caracteres) es obligatorio para RECHAZADO, NO_ENTREGADO, DEVUELTO y para revertir ENTREGADO (400). Rol sin permiso para la transición = 403. Entregado ya liquidado = 409.

Otros GET: `GET /api/bodega/rechazados` (ADMIN, OPERADOR) → `{total, paquetes[]}`; `GET /api/agencias/resumen` (ADMIN, OPERADOR) → `{agencias:{Biker|Juquila|BDO:{total,en_bodega,en_ruta,entregados,rechazados}}}`.

## Asistencia (ADMIN, OPERADOR)
- `GET /api/asistencia?fecha` (default hoy; fecha inválida 400) → `{fecha, registros[]}`.
- `POST /api/asistencia` `{id_usuario, estado: PRESENTE|RETARDO|FALTA|JUSTIFICANTE (default PRESENTE), fecha? (no futura), hora_entrada?, hora_salida?, observaciones?}` → `{ok, mensaje}`. Upsert por (usuario, fecha): lo no enviado se conserva. Si no se envía `hora_entrada` y el estado es PRESENTE/RETARDO se usa la hora actual.
- `GET /api/usuarios/repartidores-activos` → `{fecha, repartidores[{id_usuario, matricula_empleado, nombre_completo, tarifa_paquete (no para OPERADOR), telefono, agencia_asignada, estado_asistencia, hora_entrada, paquetes_en_ruta, entregados_historico}]}`.

## Usuarios (ADMIN)
- `GET /api/usuarios` → `{usuarios[]}` (nunca `password_hash`).
- `POST /api/usuarios` `{matricula_empleado, nombre, apellidos, email, password, id_rol 2|3, tarifa_paquete (>0, <=1000, repartidor), agencia_asignada, telefono}` → 201 `{id_usuario}`; duplicado 409. Nace con cambio de contraseña obligatorio.
- `PUT /api/usuarios/:id` parcial: `nombre, apellidos, email, telefono, tarifa_paquete, agencia_asignada` (Biker|Juquila|BDO). Otros campos se ignoran; sin campos válidos 400; correo repetido 409; 404. `tarifa_paquete` solo se aplica a repartidores. → `{ok, mensaje, usuario}`.
- `PATCH /api/usuarios/:id/estado` `{activo: true|false}` (booleano real). A sí mismo 403; repartidor con paquetes ASIGNADO/EN_RUTA 409. Desactivar cierra sus sesiones. → `{ok, mensaje, usuario}`.
- `POST /api/usuarios/:id/restablecer-password` `{password (>=8)}` → `{ok, mensaje}`. A sí mismo 403. Fuerza cambio al próximo login y cierra sus sesiones.

## Cortes y nómina
Un corte (repartidor, fecha) paga **todas** las entregas ENTREGADO de ese repartidor sin corte y con `date(fecha_entrega) <= fecha`, y las marca. Importes, conteos y tarifa los calcula el servidor; las entregas se atribuyen por `date(fecha_entrega)` e `id_repartidor`. Un repartidor inactivo con pendientes se puede pagar.

Métricas del día de un repartidor: `entregados`; `rechazados` = paquetes distintos con movimiento RECHAZADO/NO_ENTREGADO ese día con ese repartidor (aunque luego se reasignen); `asignados` = entregados + rechazados (sin contar los que él mismo entregó ese día) + (solo hoy) sus ASIGNADO/EN_RUTA actuales; `efectividad` = entregados/asignados*100 con 1 decimal (0 si no hay).

**`GET /api/cortes/calcular-preliminar?id_repartidor&fecha`** (ADMIN; REPARTIDOR forzado a sí mismo; OPERADOR 403; `fecha` default hoy, no futura)
```json
{"ok": true, "repartidor": {"id_usuario": 3, "matricula_empleado": "REP-001", "nombre": "Alejandro Torres López", "tarifa_paquete": 20.0, "agencia_asignada": "Juquila", "activo": 1},
 "fecha_corte": "2026-11-30", "tarifa": 20.0, "entregas_pendientes": 2, "subtotal_entregas": 40.0,
 "metricas": {"asignados": 5, "entregados": 2, "rechazados": 2, "no_entregados": 0, "en_ruta": 1, "efectividad": 40.0},
 "corte_existente": null}
```
`corte_existente` es la fila del corte si ya existe para esa fecha. 404 si no es repartidor.

**`GET /api/cortes/pendientes?fecha`** (ADMIN) — repartidores activos, o inactivos con pendientes:
```json
{"ok": true, "fecha": "2026-11-30", "repartidores": [{"id_usuario": 3, "matricula_empleado": "REP-001", "nombre": "Alejandro Torres López", "agencia_asignada": "Juquila", "activo": true, "tarifa": 20.0, "entregados_hoy": 2, "asignados_hoy": 5, "rechazados_hoy": 2, "efectividad": 40.0, "entregas_pendientes": 2, "total_pendiente": 40.0, "pagado_en_fecha": null}]}
```
`pagado_en_fecha` = `total_pagar` del corte de esa fecha, o `null`.

**`POST /api/cortes`** (ADMIN) — solo se leen `id_repartidor`, `fecha_corte` (default hoy, no futura), `bono_adicional >= 0`, `descuentos >= 0`, `observaciones` (obligatoria si hay bono o descuento > 0); montos se redondean a 2 decimales; cualquier otro campo se ignora.
```json
// 201
{"ok": true, "mensaje": "Corte liquidado por $40.00 MXN", "total_pagar": 40.0,
 "corte": {"id_corte": 1, "id_repartidor": 3, "fecha_corte": "2026-11-30", "total_entregados": 2, "tarifa_aplicada": 20.0, "subtotal_entregas": 40.0, "bono_adicional": 0.0, "descuentos": 0.0, "total_pagar": 40.0, "estado_pago": "PAGADO"}}
```
Errores: 400 (monto negativo/no numérico/no finito, fecha futura o inválida, falta observación, descuento > subtotal + bono), 404 repartidor, 409 (ya existe corte de ese repartidor y fecha: no se sobrescribe; o no hay entregas pendientes).

**`POST /api/cortes/liquidar-todo`** `{fecha?}` (ADMIN) — atómico; liquida a todos con pendientes sin bono ni descuento:
```json
{"ok": true, "fecha": "2026-11-30", "cantidad": 2, "total": 58.0, "omitidos": [{"id_usuario": 4, "nombre": "Jorge Luis Pérez Morales", "motivo": "Ya existe un corte para esta fecha"}]}
```
`omitidos`: tienen pendientes pero ya hay corte ese día. Quien no tiene pendientes no aparece.

`GET /api/cortes` (ADMIN) → `{cortes[]}` con `nombre_repartidor`, `nombre_administrador`.

**`GET /api/nomina/semanal?id_repartidor&fecha`** (ADMIN con `id_repartidor` obligatorio; REPARTIDOR siempre el propio; OPERADOR 403; `fecha` cualquier día de la semana, default hoy, puede ser futura)
```json
{"ok": true, "repartidor": {"id_usuario": 3, "nombre": "Alejandro Torres López"},
 "semana_inicio": "2025-09-29", "semana_fin": "2025-10-04",
 "dias": [{"dia": "Lunes", "fecha": "2025-09-29", "asignados": 2, "entregados": 2, "rechazados": 0, "efectividad": 100.0, "tarifa": 15.0, "paga": 30.0, "estado": "LIQUIDADO"}],
 "totales": {"asignados": 4, "entregados": 3, "rechazados": 1, "efectividad": 75.0, "paga": 50.0, "liquidado": 30.0, "pendiente": 20.0, "bonos": 5.0, "descuentos": 2.0, "neto": 53.0},
 "hoy": {"entregados": 2, "paga": 40.0}}
```
`dias`: lunes a sábado, más Domingo solo si tuvo actividad (`semana_fin` es el último día incluido). `estado`: `LIQUIDADO` (todas las entregas del día en un corte), `POR_LIQUIDAR`, `SIN_ENTREGAS`, `FUTURO`. Lo ya pagado usa la tarifa de su corte; lo pendiente, la vigente (`tarifa` del día = paga/entregados). `bonos`/`descuentos`: de cortes con `fecha_corte` dentro de la semana. `neto = paga + bonos - descuentos`. `hoy` es independiente de la semana pedida.

## Dashboard (ADMIN)
`GET /api/dashboard/metricas` → `{ok, fecha, paquetes{...conteos, efectividad_porcentaje}, agencias{}, asistencia{}, rendimiento[{id_usuario, repartidor, matricula_empleado, tarifa_paquete, agencia_asignada, estado_asistencia, total_asignados, entregados, rechazados, en_ruta, efectividad_porcentaje, cobro_estimado_hoy}], mensual[{mes:"AAAA-MM", entregados, comisiones}] (últimos 6 meses, el actual al final), finanzas{nomina_liquidada_mes, pendiente_total, tarifa_promedio}}`. `rendimiento` usa las entregas reales de hoy; sin datos, efectividad 0.
