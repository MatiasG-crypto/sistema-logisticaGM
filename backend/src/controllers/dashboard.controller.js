/**
 * Archivo: dashboard.controller.js
 * Propósito: Proveer KPIs y métricas consolidadas en tiempo real para el Panel Operativo (RF-06).
 */

const { pool } = require('../config/db');

/**
 * Obtener métricas consolidadas del Dashboard Operativo
 * GET /api/dashboard/metricas
 */
async function obtenerMetricasGenerales(req, res) {
    try {
        const hoy = new Date().toISOString().slice(0, 10);

        // 1. Conteo de paquetes por estado
        const [paquetesKpi] = await pool.query(`
            SELECT 
                COUNT(*) AS total_paquetes,
                COUNT(CASE WHEN estado_paquete = 'EN_BODEGA' THEN 1 END) AS en_bodega,
                COUNT(CASE WHEN estado_paquete = 'ASIGNADO' THEN 1 END) AS asignados,
                COUNT(CASE WHEN estado_paquete = 'EN_RUTA' THEN 1 END) AS en_ruta,
                COUNT(CASE WHEN estado_paquete = 'ENTREGADO' THEN 1 END) AS entregados,
                COUNT(CASE WHEN estado_paquete = 'RECHAZADO' THEN 1 END) AS rechazados,
                COUNT(CASE WHEN estado_paquete = 'NO_ENTREGADO' THEN 1 END) AS no_entregados
            FROM paquetes
        `);

        // 2. Conteo de asistencia de repartidores de la jornada de hoy
        const [asistenciaKpi] = await pool.query(`
            SELECT 
                COUNT(DISTINCT u.id_usuario) AS total_plantilla_repartidores,
                COUNT(DISTINCT CASE WHEN a.estado = 'PRESENTE' THEN a.id_usuario END) AS presentes_hoy,
                COUNT(DISTINCT CASE WHEN a.estado = 'RETARDO' THEN a.id_usuario END) AS retardos_hoy,
                COUNT(DISTINCT CASE WHEN a.estado = 'FALTA' THEN a.id_usuario END) AS faltas_hoy
            FROM usuarios u
            INNER JOIN roles r ON u.id_rol = r.id_rol
            LEFT JOIN asistencia a ON u.id_usuario = a.id_usuario AND a.fecha = ?
            WHERE r.nombre_rol = 'REPARTIDOR' AND u.activo = 1
        `, [hoy]);

        // 3. Resumen de rendimiento por repartidor (Carga vs Entregas)
        const [rendimientoRepartidores] = await pool.query(`
            SELECT 
                u.id_usuario,
                CONCAT(u.nombre, ' ', u.apellidos) AS repartidor,
                u.matricula_empleado,
                COALESCE(a.estado, 'SIN_REGISTRO') AS estatus_asistencia,
                COUNT(p.id_paquete) AS paquetes_totales_asignados,
                COUNT(CASE WHEN p.estado_paquete = 'ENTREGADO' THEN 1 END) AS entregados,
                COUNT(CASE WHEN p.estado_paquete IN ('ASIGNADO', 'EN_RUTA') THEN 1 END) AS pendientes,
                COUNT(CASE WHEN p.estado_paquete IN ('RECHAZADO', 'NO_ENTREGADO') THEN 1 END) AS incidencias
            FROM usuarios u
            INNER JOIN roles r ON u.id_rol = r.id_rol
            LEFT JOIN asistencia a ON u.id_usuario = a.id_usuario AND a.fecha = ?
            LEFT JOIN paquetes p ON u.id_usuario = p.id_repartidor
            WHERE r.nombre_rol = 'REPARTIDOR' AND u.activo = 1
            GROUP BY u.id_usuario, a.estado
            ORDER BY paquetes_totales_asignados DESC
        `, [hoy]);

        // Cálculo de efectividad global de entrega (%)
        const total = paquetesKpi[0].total_paquetes || 0;
        const entregados = paquetesKpi[0].entregados || 0;
        const efectividad = total > 0 ? ((entregados / total) * 100).toFixed(1) : 0;

        return res.status(200).json({
            ok: true,
            fecha_consulta: hoy,
            metricas: {
                paquetes: {
                    ...paquetesKpi[0],
                    efectividad_porcentaje: Number(efectividad)
                },
                asistencia: asistenciaKpi[0],
                rendimiento_repartidores: rendimientoRepartidores
            }
        });

    } catch (error) {
        console.error('Error en dashboard.controller -> obtenerMetricasGenerales:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error al consultar las métricas generales del Dashboard.',
            error: error.message
        });
    }
}

module.exports = {
    obtenerMetricasGenerales
};
