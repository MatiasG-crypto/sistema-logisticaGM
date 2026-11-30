/**
 * Archivo: paquetes.controller.js
 * Propósito: Gestión de inventario de paquetes Mercado Libre, asignación y trazabilidad (RF-04, RF-05).
 */

const { pool } = require('../config/db');

/**
 * Registrar un nuevo paquete recibido en bodega (escaneo de guía Mercado Libre)
 * POST /api/paquetes
 */
async function registrarPaquete(req, res) {
    const conexion = await pool.getConnection();
    try {
        await conexion.beginTransaction();

        const {
            codigo_guia,
            remitente,
            destinatario,
            direccion_entrega,
            codigo_postal,
            zona,
            id_repartidor
        } = req.body;

        if (!codigo_guia || !destinatario || !direccion_entrega || !codigo_postal || !zona) {
            await conexion.rollback();
            return res.status(400).json({
                ok: false,
                mensaje: 'Los datos del paquete y guía Mercado Libre son obligatorios.'
            });
        }

        // Verificar si la guía ya fue registrada
        const [guiaExistente] = await conexion.query(
            `SELECT id_paquete FROM paquetes WHERE codigo_guia = ? LIMIT 1`,
            [codigo_guia.trim().toUpperCase()]
        );

        if (guiaExistente.length > 0) {
            await conexion.rollback();
            return res.status(409).json({
                ok: false,
                mensaje: `La guía de rastreo '${codigo_guia}' ya se encuentra registrada en el inventario.`
            });
        }

        const estadoInicial = id_repartidor ? 'ASIGNADO' : 'EN_BODEGA';

        const [resultado] = await conexion.query(
            `INSERT INTO paquetes (codigo_guia, remitente, destinatario, direccion_entrega, codigo_postal, zona, id_repartidor, estado_paquete)
             VALUES (?, ?, ?, ?, ?, ?, ?, ?)`,
            [
                codigo_guia.trim().toUpperCase(),
                remitente || 'Mercado Libre Fulfillment',
                destinatario.trim(),
                direccion_entrega.trim(),
                codigo_postal.trim(),
                zona.trim(),
                id_repartidor || null,
                estadoInicial
            ]
        );

        const nuevoIdPaquete = resultado.insertId;

        // Registrar en bitácora de movimientos
        await conexion.query(
            `INSERT INTO bitacora_movimientos (id_paquete, estado_anterior, estado_nuevo, id_usuario, motivo)
             VALUES (?, NULL, ?, ?, ?)`,
            [
                nuevoIdPaquete,
                estadoInicial,
                req.usuario ? req.usuario.id_usuario : 1,
                'Recepción e ingreso de paquete a almacén'
            ]
        );

        await conexion.commit();

        return res.status(201).json({
            ok: true,
            mensaje: 'Paquete de Mercado Libre registrado satisfactoriamente en almacén.',
            id_paquete: nuevoIdPaquete,
            codigo_guia: codigo_guia.toUpperCase(),
            estado: estadoInicial
        });

    } catch (error) {
        await conexion.rollback();
        console.error('Error en paquetes.controller -> registrarPaquete:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error interno al registrar el paquete.',
            error: error.message
        });
    } finally {
        conexion.release();
    }
}

/**
 * Asignar paquete a un repartidor
 * PATCH /api/paquetes/:id/asignar
 */
async function asignarPaquete(req, res) {
    const conexion = await pool.getConnection();
    try {
        await conexion.beginTransaction();

        const { id } = req.params;
        const { id_repartidor } = req.body;

        if (!id_repartidor) {
            await conexion.rollback();
            return res.status(400).json({
                ok: false,
                mensaje: 'Se debe indicar el ID del repartidor a asignar.'
            });
        }

        // Verificar existencia y estado actual del paquete
        const [paquetes] = await conexion.query(
            `SELECT id_paquete, codigo_guia, estado_paquete, id_repartidor FROM paquetes WHERE id_paquete = ?`,
            [id]
        );

        if (paquetes.length === 0) {
            await conexion.rollback();
            return res.status(404).json({ ok: false, mensaje: 'Paquete no encontrado.' });
        }

        const paquete = paquetes[0];

        // Validar que el usuario a asignar sea un repartidor activo
        const [repartidor] = await conexion.query(
            `SELECT u.id_usuario, CONCAT(u.nombre, ' ', u.apellidos) AS nombre, r.nombre_rol 
             FROM usuarios u
             INNER JOIN roles r ON u.id_rol = r.id_rol
             WHERE u.id_usuario = ? AND u.activo = 1`,
            [id_repartidor]
        );

        if (repartidor.length === 0 || repartidor[0].nombre_rol !== 'REPARTIDOR') {
            await conexion.rollback();
            return res.status(400).json({
                ok: false,
                mensaje: 'El usuario seleccionado no es un repartidor activo válido.'
            });
        }

        // Regla de Negocio: Validar que el repartidor tenga asistencia registrada hoy
        const hoy = new Date().toISOString().slice(0, 10);
        const [asistencia] = await conexion.query(
            `SELECT estado FROM asistencia WHERE id_usuario = ? AND fecha = ?`,
            [id_repartidor, hoy]
        );

        if (asistencia.length === 0 || asistencia[0].estado === 'FALTA') {
            await conexion.rollback();
            return res.status(422).json({
                ok: false,
                mensaje: `Regla operativa: No se puede asignar carga al repartidor '${repartidor[0].nombre}' porque no cuenta con asistencia activa registrada hoy (${hoy}).`
            });
        }

        // Actualizar paquete
        await conexion.query(
            `UPDATE paquetes SET id_repartidor = ?, estado_paquete = 'ASIGNADO' WHERE id_paquete = ?`,
            [id_repartidor, id]
        );

        // Bitácora
        await conexion.query(
            `INSERT INTO bitacora_movimientos (id_paquete, estado_anterior, estado_nuevo, id_usuario, motivo)
             VALUES (?, ?, 'ASIGNADO', ?, ?)`,
            [
                id,
                paquete.estado_paquete,
                req.usuario ? req.usuario.id_usuario : 1,
                `Asignación de paquete para ruta al repartidor: ${repartidor[0].nombre}`
            ]
        );

        await conexion.commit();

        return res.status(200).json({
            ok: true,
            mensaje: `Paquete asignado exitosamente al repartidor ${repartidor[0].nombre}.`
        });

    } catch (error) {
        await conexion.rollback();
        console.error('Error en paquetes.controller -> asignarPaquete:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error al asignar el paquete.',
            error: error.message
        });
    } finally {
        conexion.release();
    }
}

/**
 * Actualizar estatus del paquete (En ruta, Entregado, Rechazado, No entregado)
 * PATCH /api/paquetes/:id/estatus
 */
async function actualizarEstatusPaquete(req, res) {
    const conexion = await pool.getConnection();
    try {
        await conexion.beginTransaction();

        const { id } = req.params;
        const { nuevo_estado, motivo_incidencia } = req.body;

        const estadosValidos = ['EN_BODEGA', 'ASIGNADO', 'EN_RUTA', 'ENTREGADO', 'RECHAZADO', 'NO_ENTREGADO'];
        if (!estadosValidos.includes(nuevo_estado)) {
            await conexion.rollback();
            return res.status(400).json({
                ok: false,
                mensaje: `Estado no válido. Opciones permitidas: ${estadosValidos.join(', ')}`
            });
        }

        // Si es RECHAZADO o NO_ENTREGADO, el motivo es obligatorio
        if (['RECHAZADO', 'NO_ENTREGADO'].includes(nuevo_estado) && (!motivo_incidencia || motivo_incidencia.trim().length < 5)) {
            await conexion.rollback();
            return res.status(400).json({
                ok: false,
                mensaje: 'Para reportar un paquete rechazado o no entregado es obligatorio registrar el motivo detallado de la incidencia.'
            });
        }

        const [paquetes] = await conexion.query(`SELECT id_paquete, estado_paquete FROM paquetes WHERE id_paquete = ?`, [id]);
        if (paquetes.length === 0) {
            await conexion.rollback();
            return res.status(404).json({ ok: false, mensaje: 'Paquete no encontrado.' });
        }

        const estadoAnterior = paquetes[0].estado_paquete;
        const fechaEntrega = nuevo_estado === 'ENTREGADO' ? new Date() : null;

        await conexion.query(
            `UPDATE paquetes 
             SET estado_paquete = ?, motivo_incidencia = ?, fecha_entrega = COALESCE(?, fecha_entrega)
             WHERE id_paquete = ?`,
            [nuevo_estado, motivo_incidencia || null, fechaEntrega, id]
        );

        // Registro en bitácora
        await conexion.query(
            `INSERT INTO bitacora_movimientos (id_paquete, estado_anterior, estado_nuevo, id_usuario, motivo)
             VALUES (?, ?, ?, ?, ?)`,
            [
                id,
                estadoAnterior,
                nuevo_estado,
                req.usuario ? req.usuario.id_usuario : 1,
                motivo_incidencia || `Transición de estado de ${estadoAnterior} a ${nuevo_estado}`
            ]
        );

        await conexion.commit();

        return res.status(200).json({
            ok: true,
            mensaje: `Estatus del paquete actualizado a '${nuevo_estado}'.`
        });

    } catch (error) {
        await conexion.rollback();
        console.error('Error en paquetes.controller -> actualizarEstatusPaquete:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error interno al actualizar estatus.',
            error: error.message
        });
    } finally {
        conexion.release();
    }
}

/**
 * Listar paquetes con filtros dinámicos y paginación
 * GET /api/paquetes
 */
async function listarPaquetes(req, res) {
    try {
        const { estado, id_repartidor, zona, busqueda, fecha } = req.query;

        let sql = `
            SELECT p.id_paquete, p.codigo_guia, p.remitente, p.destinatario, p.direccion_entrega,
                   p.codigo_postal, p.zona, p.estado_paquete, p.motivo_incidencia, p.fecha_ingreso, p.fecha_entrega,
                   p.id_repartidor, CONCAT(u.nombre, ' ', u.apellidos) AS nombre_repartidor, u.matricula_empleado
            FROM paquetes p
            LEFT JOIN usuarios u ON p.id_repartidor = u.id_usuario
            WHERE 1=1
        `;
        const params = [];

        if (estado) {
            sql += ` AND p.estado_paquete = ?`;
            params.push(estado);
        }

        if (id_repartidor) {
            sql += ` AND p.id_repartidor = ?`;
            params.push(id_repartidor);
        }

        if (zona) {
            sql += ` AND p.zona = ?`;
            params.push(zona);
        }

        if (fecha) {
            sql += ` AND DATE(p.fecha_ingreso) = ?`;
            params.push(fecha);
        }

        if (busqueda) {
            sql += ` AND (p.codigo_guia LIKE ? OR p.destinatario LIKE ? OR p.direccion_entrega LIKE ?)`;
            const term = `%${busqueda}%`;
            params.push(term, term, term);
        }

        sql += ` ORDER BY p.id_paquete DESC`;

        const [paquetes] = await pool.query(sql, params);

        return res.status(200).json({
            ok: true,
            total: paquetes.length,
            paquetes
        });

    } catch (error) {
        console.error('Error en paquetes.controller -> listarPaquetes:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error al listar el inventario de paquetes.',
            error: error.message
        });
    }
}

/**
 * Obtener detalle de paquete con su historial y trazabilidad completa
 * GET /api/paquetes/:id/historial
 */
async function obtenerHistorialPaquete(req, res) {
    try {
        const { id } = req.params;

        const [paquetes] = await pool.query(
            `SELECT p.*, CONCAT(u.nombre, ' ', u.apellidos) AS nombre_repartidor
             FROM paquetes p
             LEFT JOIN usuarios u ON p.id_repartidor = u.id_usuario
             WHERE p.id_paquete = ? OR p.codigo_guia = ? LIMIT 1`,
            [id, id]
        );

        if (paquetes.length === 0) {
            return res.status(404).json({ ok: false, mensaje: 'Paquete no encontrado.' });
        }

        const paquete = paquetes[0];

        // Obtener bitácora de movimientos
        const [historial] = await pool.query(
            `SELECT b.id_bitacora, b.estado_anterior, b.estado_nuevo, b.motivo, b.fecha_movimiento,
                    CONCAT(u.nombre, ' ', u.apellidos) AS usuario_responsable, r.nombre_rol
             FROM bitacora_movimientos b
             INNER JOIN usuarios u ON b.id_usuario = u.id_usuario
             INNER JOIN roles r ON u.id_rol = r.id_rol
             WHERE b.id_paquete = ?
             ORDER BY b.fecha_movimiento ASC`,
            [paquete.id_paquete]
        );

        return res.status(200).json({
            ok: true,
            paquete,
            historial
        });

    } catch (error) {
        console.error('Error en paquetes.controller -> obtenerHistorialPaquete:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error al consultar historial del paquete.',
            error: error.message
        });
    }
}

module.exports = {
    registrarPaquete,
    asignarPaquete,
    actualizarEstatusPaquete,
    listarPaquetes,
    obtenerHistorialPaquete
};
