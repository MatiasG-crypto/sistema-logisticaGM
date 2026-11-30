/**
 * Archivo: server.js
 * Propósito: Punto de entrada del servidor backend. Inicia el servidor HTTP y valida la base de datos.
 */

const dotenv = require('dotenv');
dotenv.config();

const app = require('./app');
const { testConnection } = require('./config/db');

const PORT = process.env.PORT || 4000;

async function iniciarServidor() {
    console.log('================================================================');
    console.log('🚀 INICIANDO SISTEMA DE GESTIÓN LOGÍSTICA - TESI / BDO');
    console.log('   Residente: Gil Matias David Eduardo | Matrícula: 202219822');
    console.log('================================================================');

    // Comprobar la conexión con la base de datos
    await testConnection();

    // Iniciar escucha en el puerto designado
    app.listen(PORT, () => {
        console.log(`📡 Servidor Backend escuchando en: http://localhost:${PORT}`);
        console.log(`🩺 Healthcheck: http://localhost:${PORT}/api/health`);
        console.log(`📦 Endpoints listos para recibir peticiones del Frontend.`);
        console.log('================================================================');
    });
}

iniciarServidor();
