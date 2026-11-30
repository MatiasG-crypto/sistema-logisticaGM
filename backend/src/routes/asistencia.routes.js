/**
 * Archivo: asistencia.routes.js
 * Propósito: Endpoints para control de asistencia diaria e incidencias operativas.
 */

const express = require('express');
const router = express.Router();
const asistenciaController = require('../controllers/asistencia.controller');
const { verificarToken } = require('../middlewares/auth.middleware');
const { permitirRoles } = require('../middlewares/roles.middleware');

router.use(verificarToken);

// Consultar métricas resumen de asistencia de hoy
router.get('/resumen-hoy', permitirRoles('ADMINISTRADOR', 'OPERADOR'), asistenciaController.resumenAsistenciaHoy);

// Listar asistencias por fecha
router.get('/', permitirRoles('ADMINISTRADOR', 'OPERADOR'), asistenciaController.listarAsistencia);

// Registrar o modificar asistencia (ADMINISTRADOR y OPERADOR)
router.post('/', permitirRoles('ADMINISTRADOR', 'OPERADOR'), asistenciaController.registrarAsistencia);

// Registrar hora de salida
router.patch('/:id/salida', permitirRoles('ADMINISTRADOR', 'OPERADOR'), asistenciaController.registrarSalida);

module.exports = router;
