/**
 * Archivo: dashboard.routes.js
 * Propósito: Endpoints para obtención de métricas y analítica del Dashboard Operativo.
 */

const express = require('express');
const router = express.Router();
const dashboardController = require('../controllers/dashboard.controller');
const { verificarToken } = require('../middlewares/auth.middleware');
const { permitirRoles } = require('../middlewares/roles.middleware');

router.use(verificarToken);

// Métricas generales consolidadas
router.get('/metricas', permitirRoles('ADMINISTRADOR', 'OPERADOR'), dashboardController.obtenerMetricasGenerales);

module.exports = router;
