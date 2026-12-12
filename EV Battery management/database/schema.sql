-- =========================================================
-- EV BATTERY MANAGEMENT SYSTEM 
-- =========================================================
-- Simplified for the current college project.
--
-- TABLES:
-- 1. users
-- 2. manufacturers
-- 3. battery_models
-- 4. batteries
-- 5. battery_health_records
-- 6. ownership_history
-- 7. battery_registration_requests
-- =========================================================

DROP DATABASE IF EXISTS ev_battery_management;

CREATE DATABASE ev_battery_management;
USE ev_battery_management;


-- =========================================================
-- 1. USERS
-- =========================================================

CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    phone VARCHAR(20),
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('ADMIN', 'OWNER') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- =========================================================
-- 2. MANUFACTURERS
-- =========================================================

CREATE TABLE manufacturers (
    manufacturer_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    contact_email VARCHAR(150),
    phone VARCHAR(20),
    address VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- =========================================================
-- 3. BATTERY MODELS
-- =========================================================

CREATE TABLE battery_models (
    model_id INT AUTO_INCREMENT PRIMARY KEY,
    manufacturer_id INT NOT NULL,
    model_name VARCHAR(100) NOT NULL,

    chemistry ENUM(
        'LFP',
        'NMC',
        'NCA',
        'LMO',
        'LTO'
    ) NOT NULL,

    nominal_capacity_kwh DECIMAL(8,2) NOT NULL,
    nominal_voltage DECIMAL(8,2),
    warranty_years INT NOT NULL DEFAULT 8,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_model_manufacturer
        FOREIGN KEY (manufacturer_id)
        REFERENCES manufacturers(manufacturer_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    CONSTRAINT chk_model_capacity
        CHECK (nominal_capacity_kwh > 0),

    CONSTRAINT chk_model_voltage
        CHECK (nominal_voltage IS NULL OR nominal_voltage > 0),

    CONSTRAINT chk_warranty
        CHECK (warranty_years > 0),

    CONSTRAINT uq_manufacturer_model
        UNIQUE (manufacturer_id, model_name)
);


-- =========================================================
-- 4. BATTERIES
-- =========================================================

CREATE TABLE batteries (
    battery_id INT AUTO_INCREMENT PRIMARY KEY,
    model_id INT NOT NULL,
    serial_number VARCHAR(100) NOT NULL UNIQUE,
    manufacturing_date DATE NOT NULL,
    initial_capacity_kwh DECIMAL(8,2) NOT NULL,
    current_soc DECIMAL(5,2) DEFAULT 0,
    current_soh DECIMAL(5,2) DEFAULT 100,
    cycle_count INT DEFAULT 0,

    status ENUM(
        'MANUFACTURED',
        'ACTIVE',
        'UNDER_SERVICE',
        'NEEDS_REPLACEMENT',
        'RETIRED',
        'SECOND_LIFE',
        'RECYCLED'
    ) DEFAULT 'MANUFACTURED',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_battery_model
        FOREIGN KEY (model_id)
        REFERENCES battery_models(model_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    CONSTRAINT chk_initial_capacity
        CHECK (initial_capacity_kwh > 0),

    CONSTRAINT chk_battery_soc
        CHECK (current_soc BETWEEN 0 AND 100),

    CONSTRAINT chk_battery_soh
        CHECK (current_soh BETWEEN 0 AND 100),

    CONSTRAINT chk_battery_cycles
        CHECK (cycle_count >= 0)
);


-- =========================================================
-- 5. BATTERY HEALTH RECORDS
-- =========================================================

CREATE TABLE battery_health_records (
    health_id INT AUTO_INCREMENT PRIMARY KEY,
    battery_id INT NOT NULL,
    recorded_at DATETIME NOT NULL,
    soc DECIMAL(5,2) NOT NULL,
    soh DECIMAL(5,2) NOT NULL,
    temperature DECIMAL(6,2) NOT NULL,
    voltage DECIMAL(8,2) NOT NULL,
    current DECIMAL(8,2),
    cycle_count INT NOT NULL,
    capacity_kwh DECIMAL(8,2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_health_battery
        FOREIGN KEY (battery_id)
        REFERENCES batteries(battery_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,

    CONSTRAINT chk_health_soc
        CHECK (soc BETWEEN 0 AND 100),

    CONSTRAINT chk_health_soh
        CHECK (soh BETWEEN 0 AND 100),

    CONSTRAINT chk_health_cycles
        CHECK (cycle_count >= 0),

    CONSTRAINT chk_health_capacity
        CHECK (capacity_kwh >= 0)
);


-- =========================================================
-- 6. OWNERSHIP HISTORY
-- =========================================================

CREATE TABLE ownership_history (
    ownership_id INT AUTO_INCREMENT PRIMARY KEY,
    battery_id INT NOT NULL,
    owner_id INT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE,
    transfer_reason VARCHAR(255),

    CONSTRAINT fk_ownership_battery
        FOREIGN KEY (battery_id)
        REFERENCES batteries(battery_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,

    CONSTRAINT fk_ownership_owner
        FOREIGN KEY (owner_id)
        REFERENCES users(user_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    CONSTRAINT chk_ownership_dates
        CHECK (
            end_date IS NULL
            OR end_date >= start_date
        )
);


-- =========================================================
-- 7. BATTERY REGISTRATION REQUESTS
-- =========================================================

CREATE TABLE battery_registration_requests (
    request_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    serial_number VARCHAR(100) NOT NULL,
    request_date DATETIME DEFAULT CURRENT_TIMESTAMP,

    status ENUM(
        'PENDING',
        'APPROVED',
        'REJECTED'
    ) DEFAULT 'PENDING',

    CONSTRAINT fk_registration_request_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE
);


-- =========================================================
-- INDEXES
-- =========================================================

CREATE INDEX idx_battery_status
ON batteries(status);

CREATE INDEX idx_battery_soh
ON batteries(current_soh);

CREATE INDEX idx_health_battery_date
ON battery_health_records(battery_id, recorded_at);

CREATE INDEX idx_ownership_battery
ON ownership_history(battery_id);

CREATE INDEX idx_ownership_owner
ON ownership_history(owner_id);

CREATE INDEX idx_registration_request_status
ON battery_registration_requests(status);

CREATE INDEX idx_registration_request_user
ON battery_registration_requests(user_id);
