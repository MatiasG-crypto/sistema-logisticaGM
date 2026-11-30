/**
 * Archivo: cortes.controller.js
 * Propósito: Módulo de Cálculo de Paga, Liquidación y Cortes de Caja de Repartidores.
 * Reemplaza los procesos manuales en hojas de cálculo (Excel) con un cálculo automatizado y auditable.
 */

const { pool } = require('../config/db');

/**
 * Calcular el preliminar de corte de un repartidor en una fecha dada
 * GET /api/cortes/calcular-preliminar?id_repartidor=3&fecha=2026-10-30
 */
async function calcularPreliminar(req, res) {
    try {
        const { id_repartidor, fecha } = req.query;

        if (!id_repartidor) {
            return res.status(400).json({ ok: false, mensaje: 'El ID del repartidor es obligatorio.' });
        }

        const fechaConsulta = fecha || new Date().toISOString().slice(0, 10);

        // 1. Obtener datos y tarifa configurada del repartidor
        const [usuarios] = await pool.query(
            `SELECT id_usuario, matricula_empleado, CONCAT(nombre, ' ', apellidos) AS nombre_completo, tarifa_paquete
             FROM usuarios WHERE id_usuario = ? AND id_rol = 3`,
            [id_repartidor]
        );

        if (usuarios.length === 0) {
            return res.status(404).json({ ok: false, mensaje: 'Repartidor no encontrado o no válido.' });
        }

        const repartidor = usuarios[0];
        const tarifa = Number(repartidor.tarifa_paquete) || 18.00;

        // 2. Conteo de paquetes asignados en la jornada
        const [conteos] = await pool.query(
            `SELECT 
                COUNT(*) AS total_asignados,
                COUNT(CASE WHEN estado_paquete = 'ENTREGADO' THEN 1 END) AS total_entregados,
                COUNT(CASE WHEN estado_paquete = 'RECHAZADO' THEN 1 END) AS total_rechazados,
                COUNT(CASE WHEN estado_paquete = 'NO_ENTREGADO' THEN 1 END) AS total_no_entregados,
                COUNT(CASE WHEN estado_paquete IN ('ASIGNADO', 'EN_RUTA') THEN 1 END) AS total_pendientes
             FROM paquetes 
             WHERE id_repartidor = ? AND DATE(fecha_ingreso) = ?`,
            [id_repartidor, fechaConsulta]
        );

        const dataConteo = conteos[0];
        const subtotal = dataConteo.total_entregados * tarifa;

        // 3. Verificar si ya existe un corte guardado para esa fecha
        const [corteGuardado] = await pool.query(
            `SELECT * FROM cortes_caja WHERE id_repartidor = ? AND fecha_corte = ?`,
            [id_repartidor, fechaConsulta]
        );

        return res.status(200).json({
            ok: true,
            fecha_corte: fechaConsulta,
            repartidor: {
                id_usuario: repartidor.id_usuario,
                matricula: repartidor.matricula_empleado,
                nombre: repartidor.nombre_completo,
                tarifa_por_paquete: tarifa
            },
            metricas: dataConteo,
            subtotal_entregas: subtotal,
            corte_existente: corteGuardado.length > 0 ? corteGuardado[0] : null
        });

    } catch (error) {
        console.error('Error en cortes.controller -> calcularPreliminar:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error al calcular el corte de caja.',
            error: error.message
        });
    }
}

/**
 * Guardar o Cerrar el Corte de Caja y Liquidación del Repartidor
 * POST /api/cortes
 */
async function guardarCorte(req, res) {
    try {
        const {
            id_repartidor,
            fecha_corte,
            total_asignados,
            total_entregados,
            total_rechazados,
            total_no_entregados,
            tarifa_aplicada,
            bono_adicional,
            descuentos,
            observaciones,
            estado_pago
        } = req.body;

        if (!id_repartidor) {
            return res.status(400).json({ ok: false, mensaje: 'El ID del repartidor es requerido.' });
        }

        const fechaFinal = fecha_corte || new Date().toISOString().slice(0, 10);
        const tarifa = Number(tarifa_aplicada) || 18.00;
        const entregados = Number(total_entregados) || 0;
        const bono = Number(bono_adicional) || 0.00;
        const desc = Number(descuentos) || 0.00;

        const subtotal = entregados * tarifa;
        const totalPagar = Math.max(0, subtotal + bono - desc);
        const idAdmin = req.usuario ? req.usuario.id_usuario : 1;

        const sql = `
            INSERT INTO cortes_caja (
                id_repartidor, fecha_corte, total_asignados, total_entregados, total_rechazados,
                total_no_entregados, tarifa_aplicada, subtotal_entregas, bono_adicional,
                descuentos, total_pagar, estado_pago, observaciones, id_administrador
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON DUPLICATE KEY UPDATE
                total_asignados = VALUES(total_asignados),
                total_entregados = VALUES(total_entregados),
                total_rechazados = VALUES(total_rechazados),
                total_no_entregados = VALUES(total_no_entregados),
                tarifa_aplicada = VALUES(tarifa_aplicada),
                subtotal_entregas = VALUES(subtotal_entregas),
                bono_adicional = VALUES(bono_adicional),
                descuentos = VALUES(descuentos),
                total_pagar = VALUES(total_pagar),
                estado_pago = VALUES(estado_pago),
                observaciones = VALUES(observaciones),
                id_administrador = VALUES(id_administrador)
        `;

        await pool.query(sql, [
            id_repartidor,
            fechaFinal,
            total_asignados || 0,
            entregados,
            total_rechazados || 0,
            total_no_entregados || 0,
            tarifa,
            subtotal,
            bono,
            desc,
            totalPagar,
            estado_pago || 'PAGADO',
            observaciones || null,
            idAdmin
        ]);

        return res.status(200).json({
            ok: true,
            mensaje: `Corte de liquidación generado exitosamente para el repartidor. Total a pagar: $${totalPagar.toFixed(2)} MXN`,
            corte: {
                id_repartidor,
                fecha_corte: fechaFinal,
                entregados,
                tarifa,
                subtotal,
                bono,
                descuentos: desc,
                totalPagar,
                estado_pago: estado_pago || 'PAGADO'
            }
        });

    } catch (error) {
        console.error('Error en cortes.controller -> guardarCorte:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error al procesar el corte de caja y liquidación.',
            error: error.message
        });
    }
}

/**
 * Listar historial de cortes realizados
 * GET /api/cortes
 */
async function listarCortes(req, res) {
    try {
        const { fecha, id_repartidor } = req.query;

        let sql = `
            SELECT c.*, CONCAT(u.nombre, ' ', u.apellidos) AS nombre_repartidor, u.matricula_empleado,
                   CONCAT(adm.nombre, ' ', adm.apellidos) AS nombre_administrador
            FROM cortes_caja c
            INNER JOIN usuarios u ON c.id_repartidor = u.id_usuario
            INNER JOIN usuarios adm ON c.id_administrador = adm.id_usuario
            WHERE 1=1
        `;
        const params = [];

        if (fecha) {
            sql += ` AND c.fecha_corte = ?`;
            params.push(fecha);
        }

        if (id_repartidor) {
            sql += ` AND c.id_repartidor = ?`;
            params.push(id_repartidor);
        }

        sql += ` ORDER BY c.id_corte DESC`;

        const [cortes] = await pool.query(sql, params);

        return res.status(200).json({
            ok: true,
            total: cortes.length,
            cortes
        });

    } catch (error) {
        console.error('Error en cortes.controller -> listarCortes:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error al listar los cortes de caja.',
            error: error.message
        });
    }
}

module.exports = {
    calcularPreliminar,
    guardarCorte,
    listarCortes
};
