/**
 * Archivo: roles.middleware.js
 * Propósito: Middleware para control de acceso basado en roles (RBAC).
 * Permite proteger rutas según los roles autorizados: ADMINISTRADOR, OPERADOR, REPARTIDOR.
 */

function permitirRoles(...rolesPermitidos) {
    return (req, res, next) => {
        if (!req.usuario) {
            return res.status(401).json({
                ok: false,
                mensaje: 'Usuario no autenticado en la solicitud.'
            });
        }

        const rolUsuario = req.usuario.nombre_rol;

        if (!rolesPermitidos.includes(rolUsuario)) {
            return res.status(403).json({
                ok: false,
                mensaje: `Permiso denegado: El rol '${rolUsuario}' no tiene privilegios para ejecutar esta acción. Roles requeridos: [${rolesPermitidos.join(', ')}]`
            });
        }

        next();
    };
}

module.exports = {
    permitirRoles
};
