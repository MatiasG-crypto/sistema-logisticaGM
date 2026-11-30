/**
 * Archivo: asistencia.controller.js
 * Propósito: Registro y consulta de asistencia diaria e incidencias operativas (RF-03).
 */

const { pool } = require('../config/db');

/**
 * Registrar o actualizar asistencia diaria de un empleado/repartidor
 * POST /api/asistencia
 */
async function registrarAsistencia(req, res) {
    try {
        const { id_usuario, fecha, hora_entrada, estado, observaciones } = req.body;

        if (!id_usuario || !estado) {
            return res.status(400).json({
                ok: false,
                mensaje: 'Se requiere id_usuario y el estado de la asistencia.'
            });
        }

        const fechaRegistro = fecha || new Date().toISOString().slice(0, 10);
        const hora = hora_entrada || (estado === 'FALTA' ? null : new Date().toTimeString().slice(0, 8));

        // Verificar si ya existe registro para ese usuario y fecha (UPSERT)
        const sql = `
            INSERT INTO asistencia (id_usuario, fecha, hora_entrada, estado, observaciones)
            VALUES (?, ?, ?, ?, ?)
            ON DUPLICATE KEY UPDATE 
                hora_entrada = VALUES(hora_entrada),
                estado = VALUES(estado),
                observaciones = VALUES(observaciones),
                updated_at = CURRENT_TIMESTAMP
        `;

        await pool.query(sql, [id_usuario, fechaRegistro, hora, estado, observaciones || null]);

        return res.status(200).json({
            ok: true,
            mensaje: `Asistencia registrada correctamente con estado: ${estado}.`,
            datos: { id_usuario, fecha: fechaRegistro, hora_entrada: hora, estado }
        });

    } catch (error) {
        console.error('Error en asistencia.controller -> registrarAsistencia:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error interno al registrar la asistencia.',
            error: error.message
        });
    }
}

/**
 * Registrar hora de salida
 * PATCH /api/asistencia/:id/salida
 */
async function registrarSalida(req, res) {
    try {
        const { id } = req.params;
        const hora_salida = req.body.hora_salida || new Date().toTimeString().slice(0, 8);

        await pool.query(
            `UPDATE asistencia SET hora_salida = ? WHERE id_asistencia = ?`,
            [hora_salida, id]
        );

        return res.status(200).json({
            ok: true,
            mensaje: 'Hora de salida registrada exitosamente.',
            hora_salida
        });
    } catch (error) {
        console.error('Error en asistencia.controller -> registrarSalida:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error al registrar la salida.',
            error: error.message
        });
    }
}

/**
 * Obtener lista de asistencia por fecha (por defecto hoy)
 * GET /api/asistencia
 */
async function listarAsistencia(req, res) {
    try {
        const fecha = req.query.fecha || new Date().toISOString().slice(0, 10);

        const sql = `
            SELECT a.id_asistencia, a.fecha, a.hora_entrada, a.hora_salida, a.estado, a.observaciones,
                   u.id_usuario, u.matricula_empleado, CONCAT(u.nombre, ' ', u.apellidos) AS nombre_empleado,
                   r.nombre_rol
            FROM asistencia a
            INNER JOIN usuarios u ON a.id_usuario = u.id_usuario
            INNER JOIN roles r ON u.id_rol = r.id_rol
            WHERE a.fecha = ?
            ORDER BY a.hora_entrada ASC
        `;

        const [registros] = await pool.query(sql, [fecha]);

        return res.status(200).json({
            ok: true,
            fecha,
            total: registros.length,
            registros
        });
    } catch (error) {
        console.error('Error en asistencia.controller -> listarAsistencia:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error al consultar el reporte de asistencia.',
            error: error.message
        });
    }
}

/**
 * Resumen de métricas de asistencia del día
 * GET /api/asistencia/resumen-hoy
 */
async function resumenAsistenciaHoy(req, res) {
    try {
        const hoy = new Date().toISOString().slice(0, 10);

        const sql = `
            SELECT 
                COUNT(CASE WHEN estado = 'PRESENTE' THEN 1 END) AS presentes,
                COUNT(CASE WHEN estado = 'RETARDO' THEN 1 END) AS retardos,
                COUNT(CASE WHEN estado = 'FALTA' THEN 1 END) AS faltas,
                COUNT(CASE WHEN estado = 'JUSTIFICANTE' THEN 1 END) AS justificantes,
                COUNT(*) AS total_registrados
            FROM asistencia
            WHERE fecha = ?
        `;

        const [resumen] = await pool.query(sql, [hoy]);

        return res.status(200).json({
            ok: true,
            fecha: hoy,
            metricas: resumen[0]
        });
    } catch (error) {
        console.error('Error en asistencia.controller -> resumenAsistenciaHoy:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error al obtener el resumen de asistencia diaria.',
            error: error.message
        });
    }
}

module.exports = {
    registrarAsistencia,
    registrarSalida,
    listarAsistencia,
    resumenAsistenciaHoy
};
