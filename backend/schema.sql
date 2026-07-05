-- MySQL Database Schema for AI Fraud Detection System

CREATE DATABASE IF NOT EXISTS fraud_detection;
USE fraud_detection;

-- Drop tables if they exist to allow clean re-runs
DROP TABLE IF EXISTS fraud_alerts;
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS user_profiles;
DROP TABLE IF EXISTS users;

-- 1. Users Table
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(80) NOT NULL UNIQUE,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'user', -- 'admin' or 'user'
    status VARCHAR(20) NOT NULL DEFAULT 'active', -- 'active' or 'blocked'
    balance DECIMAL(15, 2) NOT NULL DEFAULT 1000.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. User Profiles Table
CREATE TABLE user_profiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    full_name VARCHAR(100) DEFAULT NULL,
    phone VARCHAR(20) DEFAULT NULL,
    address VARCHAR(255) DEFAULT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Transactions Table
CREATE TABLE transactions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    amount DECIMAL(15, 2) NOT NULL,
    sender_id INT DEFAULT NULL, -- Null if external deposit
    receiver_id INT DEFAULT NULL, -- Null if external withdrawal
    sender_name VARCHAR(80) NOT NULL, -- Keep names stored textually for display
    receiver_name VARCHAR(80) NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    device_type VARCHAR(50) NOT NULL, -- 'Desktop', 'Mobile', 'Tablet'
    ip_address VARCHAR(45) NOT NULL,
    location VARCHAR(100) NOT NULL,
    transaction_type VARCHAR(20) NOT NULL, -- 'transfer', 'deposit', 'withdrawal'
    risk_score FLOAT NOT NULL DEFAULT 0.0,
    fraud_probability FLOAT NOT NULL DEFAULT 0.0, -- In percentage
    fraud_prediction VARCHAR(20) NOT NULL DEFAULT 'Genuine', -- 'Fraud' or 'Genuine'
    risk_level VARCHAR(20) NOT NULL DEFAULT 'Low', -- 'Low', 'Medium', 'High'
    reason TEXT DEFAULT NULL,
    FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (receiver_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Fraud Alerts Table
CREATE TABLE fraud_alerts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    transaction_id INT NOT NULL,
    user_id INT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending', -- 'pending', 'resolved', 'dismissed'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (transaction_id) REFERENCES transactions(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Seed default Administrator account
-- Password: adminpassword (hashed using pbkdf2:sha256 in Flask)
-- The Flask application will automatically run seeds if SQLite is used or can run check if admin exists.
-- For direct SQL initialization, we insert a placeholder record:
-- Werkzeug pbkdf2:sha256:260000$hQe0Z... hash is used. We will write an automatic DB seeding script
-- inside Flask so that the admin is safely generated with correct hashing.
INSERT INTO users (id, username, email, password_hash, role, status, balance, created_at) 
VALUES (1, 'admin', 'admin@fraudshield.com', 'scrypt:32768:8:1$xT9K6B2GkS7eZf3H$f14995c7324fa3d49e89d107a6fa65e94b05a7df4efcc1b069d36372d829cc1b40280eb4c2de79d08432a514d2466e3eb39e083907c1b525042be6ef72e008d1', 'admin', 'active', 1000000.00, NOW());

-- Insert matching profile for admin
INSERT INTO user_profiles (user_id, full_name, phone, address)
VALUES (1, 'System Administrator', '+1234567890', 'Security Operations Center');
