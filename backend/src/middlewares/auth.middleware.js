/**
 * Archivo: auth.middleware.js
 * Propósito: Middleware para verificar y validar tokens JWT en cabeceras HTTP Authorization.
 * Cumple con RNF-01 (Seguridad y Control de Acceso).
 */

const jwt = require('jsonwebtoken');

function verificarToken(req, res, next) {
    const authHeader = req.headers['authorization'] || req.headers['Authorization'];

    if (!authHeader) {
        return res.status(401).json({
            ok: false,
            mensaje: 'Acceso no autorizado: No se proporcionó el token de autenticación (Bearer Token).'
        });
    }

    const tokenParts = authHeader.split(' ');
    if (tokenParts.length !== 2 || tokenParts[0] !== 'Bearer') {
        return res.status(401).json({
            ok: false,
            mensaje: 'Formato de token inválido. Estructura esperada: "Bearer <token>".'
        });
    }

    const token = tokenParts[1];

    try {
        const decoded = jwt.verify(token, process.env.JWT_SECRET || 'SecretFallbackKey2026!');
        // Se inyectan los datos del usuario decodificado en el objeto request
        req.usuario = decoded;
        next();
    } catch (error) {
        if (error.name === 'TokenExpiredError') {
            return res.status(401).json({
                ok: false,
                mensaje: 'La sesión ha expirado por inactividad. Por favor, inicie sesión nuevamente.'
            });
        }

        return res.status(403).json({
            ok: false,
            mensaje: 'Token de acceso no válido o alterado.'
        });
    }
}

module.exports = {
    verificarToken
};
