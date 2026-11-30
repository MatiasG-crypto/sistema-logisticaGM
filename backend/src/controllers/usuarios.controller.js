/**
 * Archivo: usuarios.controller.js
 * Propósito: CRUD de personal operativo, administradores y repartidores (RF-02).
 */

const bcrypt = require('bcryptjs');
const { pool } = require('../config/db');

/**
 * Listar todos los usuarios con filtro opcional por rol y estado.
 * GET /api/usuarios
 */
async function listarUsuarios(req, res) {
    try {
        const { rol, activo, busqueda } = req.query;
        let sql = `
            SELECT u.id_usuario, u.matricula_empleado, u.nombre, u.apellidos, 
                   u.email, u.telefono, u.id_rol, r.nombre_rol, u.activo, u.created_at
            FROM usuarios u
            INNER JOIN roles r ON u.id_rol = r.id_rol
            WHERE 1=1
        `;
        const params = [];

        if (rol) {
            sql += ` AND r.nombre_rol = ?`;
            params.push(rol);
        }

        if (activo !== undefined) {
            sql += ` AND u.activo = ?`;
            params.push(activo === 'true' || activo === '1' ? 1 : 0);
        }

        if (busqueda) {
            sql += ` AND (u.nombre LIKE ? OR u.apellidos LIKE ? OR u.matricula_empleado LIKE ? OR u.email LIKE ?)`;
            const term = `%${busqueda}%`;
            params.push(term, term, term, term);
        }

        sql += ` ORDER BY u.id_usuario DESC`;

        const [usuarios] = await pool.query(sql, params);

        return res.status(200).json({
            ok: true,
            total: usuarios.length,
            usuarios
        });
    } catch (error) {
        console.error('Error en usuarios.controller -> listarUsuarios:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error al obtener la lista de usuarios.',
            error: error.message
        });
    }
}

/**
 * Listar Repartidores disponibles con su estatus de asistencia de hoy.
 * GET /api/usuarios/repartidores-activos
 */
async function listarRepartidoresConAsistencia(req, res) {
    try {
        const hoy = new Date().toISOString().slice(0, 10);

        const sql = `
            SELECT u.id_usuario, u.matricula_empleado, CONCAT(u.nombre, ' ', u.apellidos) AS nombre_completo,
                   u.telefono, u.email,
                   COALESCE(a.estado, 'SIN_REGISTRO') AS estado_asistencia,
                   a.hora_entrada,
                   (SELECT COUNT(*) FROM paquetes p WHERE p.id_repartidor = u.id_usuario AND p.estado_paquete IN ('ASIGNADO', 'EN_RUTA')) AS paquetes_activos
            FROM usuarios u
            INNER JOIN roles r ON u.id_rol = r.id_rol
            LEFT JOIN asistencia a ON u.id_usuario = a.id_usuario AND a.fecha = ?
            WHERE r.nombre_rol = 'REPARTIDOR' AND u.activo = 1
            ORDER BY u.nombre ASC
        `;

        const [repartidores] = await pool.query(sql, [hoy]);

        return res.status(200).json({
            ok: true,
            fecha: hoy,
            total: repartidores.length,
            repartidores
        });
    } catch (error) {
        console.error('Error en usuarios.controller -> listarRepartidoresConAsistencia:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error al consultar repartidores y su asistencia.',
            error: error.message
        });
    }
}

/**
 * Registrar un nuevo usuario (Personal o Repartidor)
 * POST /api/usuarios
 */
async function crearUsuario(req, res) {
    try {
        const { matricula_empleado, nombre, apellidos, email, password, telefono, id_rol } = req.body;

        if (!matricula_empleado || !nombre || !apellidos || !email || !password || !id_rol) {
            return res.status(400).json({
                ok: false,
                mensaje: 'Todos los campos obligatorios deben ser completados.'
            });
        }

        // Validar si ya existe la matrícula o email
        const [existentes] = await pool.query(
            `SELECT id_usuario, matricula_empleado, email FROM usuarios WHERE matricula_empleado = ? OR email = ? LIMIT 1`,
            [matricula_empleado.trim(), email.trim()]
        );

        if (existentes.length > 0) {
            const repetido = existentes[0].matricula_empleado === matricula_empleado.trim() ? 'matrícula' : 'correo electrónico';
            return res.status(409).json({
                ok: false,
                mensaje: `Ya existe un usuario registrado con esta ${repetido}.`
            });
        }

        // Hashing de contraseña seguro con bcrypt
        const salt = await bcrypt.genSalt(10);
        const password_hash = await bcrypt.hash(password, salt);

        const [resultado] = await pool.query(
            `INSERT INTO usuarios (matricula_empleado, nombre, apellidos, email, password_hash, telefono, id_rol, activo)
             VALUES (?, ?, ?, ?, ?, ?, ?, 1)`,
            [matricula_empleado.trim().toUpperCase(), nombre.trim(), apellidos.trim(), email.trim().toLowerCase(), password_hash, telefono || null, id_rol]
        );

        return res.status(201).json({
            ok: true,
            mensaje: 'Usuario registrado exitosamente en el sistema.',
            id_usuario: resultado.insertId
        });

    } catch (error) {
        console.error('Error en usuarios.controller -> crearUsuario:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error interno al registrar el usuario.',
            error: error.message
        });
    }
}

/**
 * Actualizar datos de un usuario
 * PUT /api/usuarios/:id
 */
async function actualizarUsuario(req, res) {
    try {
        const { id } = req.params;
        const { nombre, apellidos, email, telefono, id_rol, activo, password } = req.body;

        // Comprobar existencia
        const [usuarioExiste] = await pool.query(`SELECT id_usuario FROM usuarios WHERE id_usuario = ?`, [id]);
        if (usuarioExiste.length === 0) {
            return res.status(404).json({ ok: false, mensaje: 'Usuario no encontrado.' });
        }

        let sql = `UPDATE usuarios SET nombre = ?, apellidos = ?, email = ?, telefono = ?, id_rol = ?, activo = ?`;
        const params = [nombre, apellidos, email, telefono || null, id_rol, activo !== undefined ? activo : 1];

        // Si se envió nueva contraseña, se hashea y se actualiza
        if (password && password.trim().length >= 6) {
            const salt = await bcrypt.genSalt(10);
            const password_hash = await bcrypt.hash(password, salt);
            sql += `, password_hash = ?`;
            params.push(password_hash);
        }

        sql += ` WHERE id_usuario = ?`;
        params.push(id);

        await pool.query(sql, params);

        return res.status(200).json({
            ok: true,
            mensaje: 'Datos de usuario actualizados correctamente.'
        });
    } catch (error) {
        console.error('Error en usuarios.controller -> actualizarUsuario:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error al actualizar el usuario.',
            error: error.message
        });
    }
}

/**
 * Cambiar estado de activación del usuario (Soft Delete)
 * PATCH /api/usuarios/:id/estado
 */
async function cambiarEstadoUsuario(req, res) {
    try {
        const { id } = req.params;
        const { activo } = req.body;

        await pool.query(`UPDATE usuarios SET activo = ? WHERE id_usuario = ?`, [activo ? 1 : 0, id]);

        return res.status(200).json({
            ok: true,
            mensaje: `El usuario ha sido ${activo ? 'activado' : 'desactivado'} satisfactoriamente.`
        });
    } catch (error) {
        console.error('Error en usuarios.controller -> cambiarEstadoUsuario:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error al cambiar el estado del usuario.',
            error: error.message
        });
    }
}

module.exports = {
    listarUsuarios,
    listarRepartidoresConAsistencia,
    crearUsuario,
    actualizarUsuario,
    cambiarEstadoUsuario
};
