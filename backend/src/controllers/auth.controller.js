/**
 * Archivo: auth.controller.js
 * Propósito: Controlador de Autenticación y Control de Sesiones.
 * Maneja el Login con JWT y hashing con BCrypt conforme a los requerimientos RF-01 y RNF-01.
 */

const bcrypt = require('bcryptjs');
const jwt = require('jsonwebtoken');
const { pool } = require('../config/db');

/**
 * Iniciar Sesión de Usuario (Login)
 * POST /api/auth/login
 */
async function login(req, res) {
    try {
        const { identificador, password } = req.body;

        // Validación de datos requeridos
        if (!identificador || !password) {
            return res.status(400).json({
                ok: false,
                mensaje: 'Se requiere el correo institucional/matrícula y la contraseña.'
            });
        }

        // Búsqueda del usuario por email o matrícula
        const [filas] = await pool.query(
            `SELECT u.id_usuario, u.matricula_empleado, u.nombre, u.apellidos, 
                    u.email, u.password_hash, u.id_rol, u.activo, r.nombre_rol
             FROM usuarios u
             INNER JOIN roles r ON u.id_rol = r.id_rol
             WHERE (u.email = ? OR u.matricula_empleado = ?) LIMIT 1`,
            [identificador.trim(), identificador.trim()]
        );

        if (filas.length === 0) {
            return res.status(401).json({
                ok: false,
                mensaje: 'Credenciales inválidas: Usuario no encontrado.'
            });
        }

        const usuario = filas[0];

        // Verificación de estado activo
        if (!usuario.activo) {
            return res.status(403).json({
                ok: false,
                mensaje: 'Cuenta inactiva. Por favor, comuníquese con el Administrador del sistema.'
            });
        }

        // Comparación de contraseñas mediante BCrypt
        const passwordValido = await bcrypt.compare(password, usuario.password_hash);
        if (!passwordValido) {
            return res.status(401).json({
                ok: false,
                mensaje: 'Credenciales inválidas: Contraseña incorrecta.'
            });
        }

        // Generación del token JWT
        const payload = {
            id_usuario: usuario.id_usuario,
            matricula_empleado: usuario.matricula_empleado,
            nombre: `${usuario.nombre} ${usuario.apellidos}`,
            email: usuario.email,
            id_rol: usuario.id_rol,
            nombre_rol: usuario.nombre_rol
        };

        const secretKey = process.env.JWT_SECRET || 'SecretFallbackKey2026!';
        const expiresIn = process.env.JWT_EXPIRES_IN || '8h';

        const token = jwt.sign(payload, secretKey, { expiresIn });

        return res.status(200).json({
            ok: true,
            mensaje: 'Autenticación exitosa. Bienvenido al Sistema de Gestión Logística.',
            token,
            usuario: {
                id_usuario: usuario.id_usuario,
                matricula_empleado: usuario.matricula_empleado,
                nombre_completo: `${usuario.nombre} ${usuario.apellidos}`,
                email: usuario.email,
                rol: usuario.nombre_rol
            }
        });

    } catch (error) {
        console.error('Error en auth.controller -> login:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error interno en el servidor durante la autenticación.',
            error: error.message
        });
    }
}

/**
 * Obtener perfil del usuario autenticado
 * GET /api/auth/perfil
 */
async function perfil(req, res) {
    try {
        const id_usuario = req.usuario.id_usuario;

        const [filas] = await pool.query(
            `SELECT u.id_usuario, u.matricula_empleado, u.nombre, u.apellidos, 
                    u.email, u.telefono, u.activo, r.id_rol, r.nombre_rol, u.created_at
             FROM usuarios u
             INNER JOIN roles r ON u.id_rol = r.id_rol
             WHERE u.id_usuario = ? LIMIT 1`,
            [id_usuario]
        );

        if (filas.length === 0) {
            return res.status(404).json({
                ok: false,
                mensaje: 'Usuario no localizado en la base de datos.'
            });
        }

        return res.status(200).json({
            ok: true,
            usuario: filas[0]
        });
    } catch (error) {
        console.error('Error en auth.controller -> perfil:', error);
        return res.status(500).json({
            ok: false,
            mensaje: 'Error al consultar el perfil de usuario.',
            error: error.message
        });
    }
}

module.exports = {
    login,
    perfil
};
