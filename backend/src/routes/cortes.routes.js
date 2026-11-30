/**
 * Archivo: cortes.routes.js
 * Propósito: Endpoints para cálculo de paga, liquidación y cortes de caja.
 */

const express = require('express');
const router = express.Router();
const cortesController = require('../controllers/cortes.controller');
const { verificarToken } = require('../middlewares/auth.middleware');
const { permitirRoles } = require('../middlewares/roles.middleware');

router.use(verificarToken);

// Calcular preliminar en tiempo real (ADMIN y OPERADOR)
router.get('/calcular-preliminar', permitirRoles('ADMINISTRADOR', 'OPERADOR'), cortesController.calcularPreliminar);

// Listar historial de cortes
router.get('/', permitirRoles('ADMINISTRADOR', 'OPERADOR'), cortesController.listarCortes);

// Guardar/Cerrar corte de caja
router.post('/', permitirRoles('ADMINISTRADOR'), cortesController.guardarCorte);

module.exports = router;
