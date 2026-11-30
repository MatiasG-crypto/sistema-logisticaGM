-- =====================================================================
-- SISTEMA DE GESTIÓN LOGÍSTICA DE PAQUETES MERCADO LIBRE
-- Y CONTROL OPERATIVO DE REPARTIDORES
-- Institución: Tecnológico de Estudios Superiores de Ixtapaluca (TESI)
-- Empresa: BDO Soluciones Efectivas
-- Residente: Gil Matias David Eduardo (Matrícula: 202219822)
-- Base de Datos: MySQL 8.0+ / MariaDB 10.4+
-- =====================================================================

CREATE DATABASE IF NOT EXISTS `logistica_paqueteria_db` 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

USE `logistica_paqueteria_db`;

-- Desactivar temporalmente revisión de llaves foráneas para reinicialización limpia
SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS `cortes_caja`;
DROP TABLE IF EXISTS `bitacora_movimientos`;
DROP TABLE IF EXISTS `paquetes`;
DROP TABLE IF EXISTS `asistencia`;
DROP TABLE IF EXISTS `usuarios`;
DROP TABLE IF EXISTS `roles`;
SET FOREIGN_KEY_CHECKS = 1;

-- -----------------------------------------------------
-- 1. TABLA: roles
-- -----------------------------------------------------
CREATE TABLE `roles` (
    `id_rol` INT AUTO_INCREMENT PRIMARY KEY,
    `nombre_rol` VARCHAR(50) NOT NULL UNIQUE,
    `descripcion` VARCHAR(255) NULL,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------
-- 2. TABLA: usuarios
-- -----------------------------------------------------
CREATE TABLE `usuarios` (
    `id_usuario` INT AUTO_INCREMENT PRIMARY KEY,
    `matricula_empleado` VARCHAR(30) NOT NULL UNIQUE,
    `nombre` VARCHAR(100) NOT NULL,
    `apellidos` VARCHAR(100) NOT NULL,
    `email` VARCHAR(120) NOT NULL UNIQUE,
    `password_hash` VARCHAR(255) NOT NULL,
    `telefono` VARCHAR(20) NULL,
    `id_rol` INT NOT NULL,
    `tarifa_paquete` DECIMAL(10,2) NOT NULL DEFAULT 18.00 COMMENT 'Tarifa en MXN que se paga por paquete entregado',
    `activo` TINYINT(1) DEFAULT 1,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_usuario_rol` FOREIGN KEY (`id_rol`) 
        REFERENCES `roles` (`id_rol`) 
        ON UPDATE CASCADE 
        ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------
-- 3. TABLA: asistencia
-- -----------------------------------------------------
CREATE TABLE `asistencia` (
    `id_asistencia` INT AUTO_INCREMENT PRIMARY KEY,
    `id_usuario` INT NOT NULL,
    `fecha` DATE NOT NULL,
    `hora_entrada` TIME NULL,
    `hora_salida` TIME NULL,
    `estado` ENUM('PRESENTE', 'FALTA', 'RETARDO', 'JUSTIFICANTE') NOT NULL DEFAULT 'PRESENTE',
    `observaciones` TEXT NULL,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_asistencia_usuario` FOREIGN KEY (`id_usuario`) 
        REFERENCES `usuarios` (`id_usuario`) 
        ON UPDATE CASCADE 
        ON DELETE CASCADE,
    CONSTRAINT `uk_usuario_fecha_asistencia` UNIQUE (`id_usuario`, `fecha`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------
-- 4. TABLA: paquetes
-- -----------------------------------------------------
CREATE TABLE `paquetes` (
    `id_paquete` INT AUTO_INCREMENT PRIMARY KEY,
    `codigo_guia` VARCHAR(100) NOT NULL UNIQUE COMMENT 'Guía o Tracking de Mercado Libre',
    `remitente` VARCHAR(150) NULL DEFAULT 'Mercado Libre Fulfillment',
    `destinatario` VARCHAR(150) NOT NULL,
    `direccion_entrega` TEXT NOT NULL,
    `codigo_postal` VARCHAR(10) NOT NULL,
    `zona` VARCHAR(60) NOT NULL COMMENT 'Zona operativa ej. Ixtapaluca Centro, Ayotla, Zoquiapan',
    `id_repartidor` INT NULL COMMENT 'FK hacia el usuario con rol de Repartidor',
    `estado_paquete` ENUM('EN_BODEGA', 'ASIGNADO', 'EN_RUTA', 'ENTREGADO', 'RECHAZADO', 'NO_ENTREGADO') 
        NOT NULL DEFAULT 'EN_BODEGA',
    `motivo_incidencia` VARCHAR(255) NULL COMMENT 'Razón de rechazo o devolución si aplica',
    `fecha_ingreso` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `fecha_entrega` TIMESTAMP NULL,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_paquete_repartidor` FOREIGN KEY (`id_repartidor`) 
        REFERENCES `usuarios` (`id_usuario`) 
        ON UPDATE CASCADE 
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------
-- 5. TABLA: bitacora_movimientos (Trazabilidad y Auditoría)
-- -----------------------------------------------------
CREATE TABLE `bitacora_movimientos` (
    `id_bitacora` INT AUTO_INCREMENT PRIMARY KEY,
    `id_paquete` INT NOT NULL,
    `estado_anterior` VARCHAR(50) NULL,
    `estado_nuevo` VARCHAR(50) NOT NULL,
    `id_usuario` INT NOT NULL COMMENT 'Usuario administrativo/operador que generó el cambio',
    `motivo` VARCHAR(255) NULL,
    `fecha_movimiento` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_bitacora_paquete` FOREIGN KEY (`id_paquete`) 
        REFERENCES `paquetes` (`id_paquete`) 
        ON UPDATE CASCADE 
        ON DELETE CASCADE,
    CONSTRAINT `fk_bitacora_usuario` FOREIGN KEY (`id_usuario`) 
        REFERENCES `usuarios` (`id_usuario`) 
        ON UPDATE CASCADE 
        ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------
-- 6. TABLA: cortes_caja (Cálculo de paga y liquidación por repartidor)
-- -----------------------------------------------------
CREATE TABLE `cortes_caja` (
    `id_corte` INT AUTO_INCREMENT PRIMARY KEY,
    `id_repartidor` INT NOT NULL,
    `fecha_corte` DATE NOT NULL,
    `total_asignados` INT NOT NULL DEFAULT 0,
    `total_entregados` INT NOT NULL DEFAULT 0,
    `total_rechazados` INT NOT NULL DEFAULT 0,
    `total_no_entregados` INT NOT NULL DEFAULT 0,
    `tarifa_aplicada` DECIMAL(10,2) NOT NULL DEFAULT 18.00,
    `subtotal_entregas` DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    `bono_adicional` DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    `descuentos` DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    `total_pagar` DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    `estado_pago` ENUM('PENDIENTE', 'PAGADO') NOT NULL DEFAULT 'PENDIENTE',
    `observaciones` TEXT NULL,
    `id_administrador` INT NOT NULL COMMENT 'Usuario que procesó el corte',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_corte_repartidor` FOREIGN KEY (`id_repartidor`) 
        REFERENCES `usuarios` (`id_usuario`) 
        ON UPDATE CASCADE 
        ON DELETE RESTRICT,
    CONSTRAINT `fk_corte_admin` FOREIGN KEY (`id_administrador`) 
        REFERENCES `usuarios` (`id_usuario`) 
        ON UPDATE CASCADE 
        ON DELETE RESTRICT,
    CONSTRAINT `uk_corte_repartidor_fecha` UNIQUE (`id_repartidor`, `fecha_corte`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------
-- ÍNDICES DE RENDIMIENTO (RNF-02 & RNF-04)
-- -----------------------------------------------------
CREATE INDEX `idx_paquetes_guia` ON `paquetes` (`codigo_guia`);
CREATE INDEX `idx_paquetes_estado` ON `paquetes` (`estado_paquete`);
CREATE INDEX `idx_paquetes_repartidor` ON `paquetes` (`id_repartidor`);
CREATE INDEX `idx_asistencia_fecha` ON `asistencia` (`fecha`);
CREATE INDEX `idx_asistencia_usuario_fecha` ON `asistencia` (`id_usuario`, `fecha`);

-- -----------------------------------------------------
-- SEED DATA: DATOS INICIALES DEL SISTEMA
-- -----------------------------------------------------
INSERT INTO `roles` (`id_rol`, `nombre_rol`, `descripcion`) VALUES
(1, 'ADMINISTRADOR', 'Acceso total a métricas, administración de usuarios, asignación y auditoría'),
(2, 'OPERADOR', 'Gestión de bodega, escaneo de guías, asignación de paquetes y registro de asistencia'),
(3, 'REPARTIDOR', 'Consulta de ruta diaria asignada y reporte de entregas/incidencias en campo');

-- Contraseña por defecto para todos los usuarios semilla: "Admin1234#"
-- Generado con bcrypt salt rounds 10: $2a$10$wOqZpS76h2n74c3yqP1e2uHjKq0J9Jd1h.CjXnZ3s4aNlXgZlMkWK
INSERT INTO `usuarios` (`id_usuario`, `matricula_empleado`, `nombre`, `apellidos`, `email`, `password_hash`, `telefono`, `id_rol`, `activo`) VALUES
(1, 'ADM-001', 'David Eduardo', 'Gil Matias', 'admin@bdo.com.mx', '$2a$10$7qB2v34Hq6.C4Y21kZ81vOsYkYgD3lB2Q1/8hJg1L5O1fFhHhFfa.', '5512345678', 1, 1),
(2, 'OPE-001', 'Carlos', 'Mendoza Ramos', 'operador@bdo.com.mx', '$2a$10$7qB2v34Hq6.C4Y21kZ81vOsYkYgD3lB2Q1/8hJg1L5O1fFhHhFfa.', '5523456789', 2, 1),
(3, 'REP-001', 'Alejandro', 'Torres López', 'repartidor1@bdo.com.mx', '$2a$10$7qB2v34Hq6.C4Y21kZ81vOsYkYgD3lB2Q1/8hJg1L5O1fFhHhFfa.', '5534567890', 3, 1),
(4, 'REP-002', 'Jorge Luis', 'Pérez Morales', 'repartidor2@bdo.com.mx', '$2a$10$7qB2v34Hq6.C4Y21kZ81vOsYkYgD3lB2Q1/8hJg1L5O1fFhHhFfa.', '5545678901', 3, 1),
(5, 'REP-003', 'Manuel', 'Reyes Flores', 'repartidor3@bdo.com.mx', '$2a$10$7qB2v34Hq6.C4Y21kZ81vOsYkYgD3lB2Q1/8hJg1L5O1fFhHhFfa.', '5556789012', 3, 1);

-- Registro de Asistencia Semilla para la jornada de hoy
INSERT INTO `asistencia` (`id_usuario`, `fecha`, `hora_entrada`, `estado`, `observaciones`) VALUES
(3, CURRENT_DATE(), '07:45:00', 'PRESENTE', 'Llegó puntual al patio de maniobras'),
(4, CURRENT_DATE(), '08:15:00', 'RETARDO', 'Retardo de 15 minutos justificado por tráfico'),
(5, CURRENT_DATE(), NULL, 'FALTA', 'Sin notificación previa');

-- Registro de Paquetes Mercado Libre Semilla
INSERT INTO `paquetes` (`codigo_guia`, `remitente`, `destinatario`, `direccion_entrega`, `codigo_postal`, `zona`, `id_repartidor`, `estado_paquete`, `motivo_incidencia`) VALUES
('ML-MX-9823019283-A', 'Fulfillment Tepotzotlán', 'Roberto Sánchez', 'Av. Cuauhtémoc Mz 14 Lt 5, Col. Centro', '56530', 'Ixtapaluca Centro', 3, 'EN_RUTA', NULL),
('ML-MX-4729103847-B', 'Fulfillment Tepotzotlán', 'María del Carmen Luna', 'Calle Zaragoza #45, Bo. San Pedro', '56530', 'Ixtapaluca Centro', 3, 'ENTREGADO', NULL),
('ML-MX-1928374650-C', 'Vendedor Mercado Líder', 'Gerardo Hinojosa', 'Circuito San Jerónimo #12', '56560', 'Ayotla', 4, 'ASIGNADO', NULL),
('ML-MX-8273649102-D', 'Fulfillment Tepotzotlán', 'Patricia Velázquez', 'Carr. Federal Méx-Pue km 31, Zoquiapan', '56530', 'Zoquiapan', NULL, 'EN_BODEGA', NULL),
('ML-MX-6372819024-E', 'Mercado Libre Oficial', 'Fernando Aguilar', 'Calle Hidalgo Mz 2 Lt 8, Col. San Francisco', '56530', 'Ixtapaluca Centro', 3, 'NO_ENTREGADO', 'Domicilio cerrado - Destinatario ausente');

-- Bitácora inicial
INSERT INTO `bitacora_movimientos` (`id_paquete`, `estado_anterior`, `estado_nuevo`, `id_usuario`, `motivo`) VALUES
(1, 'ASIGNADO', 'EN_RUTA', 1, 'Salida de repartidor Alejandro Torres a ruta'),
(2, 'EN_RUTA', 'ENTREGADO', 3, 'Entrega confirmada con firma'),
(3, 'EN_BODEGA', 'ASIGNADO', 2, 'Asignado en estación a Jorge Luis Pérez'),
(4, NULL, 'EN_BODEGA', 2, 'Ingreso a bodega por recepción matutina'),
(5, 'EN_RUTA', 'NO_ENTREGADO', 3, 'Se visitó el domicilio a las 14:30 hrs sin respuesta');
