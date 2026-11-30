/**
 * Archivo: usuarios.routes.js
 * Propósito: Endpoints para gestión de usuarios y personal repartidor.
 */

const express = require('express');
const router = express.Router();
const usuariosController = require('../controllers/usuarios.controller');
const { verificarToken } = require('../middlewares/auth.middleware');
const { permitirRoles } = require('../middlewares/roles.middleware');

// Todas las rutas requieren autenticación
router.use(verificarToken);

// Obtener repartidores activos con estatus de asistencia (Permitido para ADMIN y OPERADOR)
router.get('/repartidores-activos', permitirRoles('ADMINISTRADOR', 'OPERADOR'), usuariosController.listarRepartidoresConAsistencia);

// Listar usuarios (ADMIN y OPERADOR)
router.get('/', permitirRoles('ADMINISTRADOR', 'OPERADOR'), usuariosController.listarUsuarios);

// Crear usuario (Solo ADMINISTRADOR)
router.post('/', permitirRoles('ADMINISTRADOR'), usuariosController.crearUsuario);

// Actualizar usuario (Solo ADMINISTRADOR)
router.put('/:id', permitirRoles('ADMINISTRADOR'), usuariosController.actualizarUsuario);

// Activar o desactivar usuario (Solo ADMINISTRADOR)
router.patch('/:id/estado', permitirRoles('ADMINISTRADOR'), usuariosController.cambiarEstadoUsuario);

module.exports = router;
