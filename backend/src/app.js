/**
 * Archivo: app.js
 * Propósito: Configuración central de la aplicación Express, middlewares globales y montaje de rutas API.
 */

const express = require('express');
const cors = require('cors');

// Importación de módulos de rutas
const authRoutes = require('./routes/auth.routes');
const usuariosRoutes = require('./routes/usuarios.routes');
const asistenciaRoutes = require('./routes/asistencia.routes');
const paquetesRoutes = require('./routes/paquetes.routes');
const dashboardRoutes = require('./routes/dashboard.routes');
const cortesRoutes = require('./routes/cortes.routes');

const app = express();

// Middlewares Globales
app.use(cors({
    origin: '*', // Permite peticiones locales de desarrollo
    methods: ['GET', 'POST', 'PUT', 'PATCH', 'DELETE'],
    allowedHeaders: ['Content-Type', 'Authorization']
}));

app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Endpoint de Verificación de Estado (Healthcheck)
app.get('/api/health', (req, res) => {
    res.status(200).json({
        ok: true,
        sistema: 'Sistema Web de Gestión Logística de Paquetes Mercado Libre y Control Operativo de Repartidores',
        institucion: 'TESI - Tecnológico de Estudios Superiores de Ixtapaluca',
        version: '1.0.0',
        timestamp: new Date().toISOString()
    });
});

// Montaje de Rutas de la API REST
app.use('/api/auth', authRoutes);
app.use('/api/usuarios', usuariosRoutes);
app.use('/api/asistencia', asistenciaRoutes);
app.use('/api/paquetes', paquetesRoutes);
app.use('/api/dashboard', dashboardRoutes);
app.use('/api/cortes', cortesRoutes);

// Manejador de rutas no encontradas (404)
app.use((req, res, next) => {
    res.status(404).json({
        ok: false,
        mensaje: `La ruta solicitada [${req.method} ${req.originalUrl}] no existe en este servidor API.`
    });
});

// Manejador global de excepciones y errores no controlados (500)
app.use((err, req, res, next) => {
    console.error('⚠️ [GLOBAL ERROR HANDLER]:', err);
    res.status(err.status || 500).json({
        ok: false,
        mensaje: err.message || 'Se produjo un error interno inesperado en el servidor.',
        error: process.env.NODE_ENV === 'development' ? err.stack : undefined
    });
});

module.exports = app;
