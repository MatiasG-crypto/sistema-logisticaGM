/**
 * Archivo: db.js
 * Propósito: Módulo de configuración y conexión a la base de datos MySQL relacional.
 * Utiliza un pool de conexiones optimizado con promesas para alto rendimiento.
 * Proyecto: Sistema Web de Gestión Logística de Paquetes Mercado Libre - TESI
 */

const mysql = require('mysql2/promise');
const dotenv = require('dotenv');

dotenv.config();

// Configuración del Pool de conexiones para gestión eficiente de recursos
const pool = mysql.createPool({
    host: process.env.DB_HOST || 'localhost',
    port: Number(process.env.DB_PORT) || 3306,
    user: process.env.DB_USER || 'root',
    password: process.env.DB_PASSWORD || '',
    database: process.env.DB_NAME || 'logistica_paqueteria_db',
    waitForConnections: true,
    connectionLimit: 15,
    queueLimit: 0,
    timezone: '-06:00', // Zona horaria de México Centro
    dateStrings: true
});

/**
 * Función para probar la conectividad con la base de datos MySQL al inicio.
 */
async function testConnection() {
    try {
        const connection = await pool.getConnection();
        console.log('✅ [DATABASE] Conexión exitosa a MySQL: ' + (process.env.DB_NAME || 'logistica_paqueteria_db'));
        connection.release();
        return true;
    } catch (error) {
        console.error('❌ [DATABASE ERROR] Error crítico al conectar a la base de datos MySQL:');
        console.error(`   Código: ${error.code} | Mensaje: ${error.message}`);
        console.error('   Verifique que MySQL (XAMPP/WAMP/Servicio Local) esté ejecutándose y que la base de datos exista.');
        return false;
    }
}

module.exports = {
    pool,
    testConnection
};
