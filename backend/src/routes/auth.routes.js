/**
 * Archivo: auth.routes.js
 * Propósito: Definición de rutas y endpoints para autenticación y perfil.
 */

const express = require('express');
const router = express.Router();
const authController = require('../controllers/auth.controller');
const { verificarToken } = require('../middlewares/auth.middleware');

// Rutas públicas
router.post('/login', authController.login);

// Rutas protegidas (Requieren token JWT)
router.get('/perfil', verificarToken, authController.perfil);

module.exports = router;
