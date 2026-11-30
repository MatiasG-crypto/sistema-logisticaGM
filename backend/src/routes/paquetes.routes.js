/**
 * Archivo: paquetes.routes.js
 * Propósito: Endpoints para gestión de inventario, guías de Mercado Libre y trazabilidad.
 */

const express = require('express');
const router = express.Router();
const paquetesController = require('../controllers/paquetes.controller');
const { verificarToken } = require('../middlewares/auth.middleware');
const { permitirRoles } = require('../middlewares/roles.middleware');

router.use(verificarToken);

// Listar paquetes con filtros
router.get('/', paquetesController.listarPaquetes);

// Obtener detalle e historial de bitácora
router.get('/:id/historial', paquetesController.obtenerHistorialPaquete);

// Registrar paquete nuevo (ADMIN y OPERADOR)
router.post('/', permitirRoles('ADMINISTRADOR', 'OPERADOR'), paquetesController.registrarPaquete);

// Asignar paquete a un repartidor (ADMIN y OPERADOR)
router.patch('/:id/asignar', permitirRoles('ADMINISTRADOR', 'OPERADOR'), paquetesController.asignarPaquete);

// Actualizar estatus (ADMIN, OPERADOR y REPARTIDOR)
router.patch('/:id/estatus', permitirRoles('ADMINISTRADOR', 'OPERADOR', 'REPARTIDOR'), paquetesController.actualizarEstatusPaquete);

module.exports = router;
