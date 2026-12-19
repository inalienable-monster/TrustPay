-- TrustPay MySQL 8.0+ Database Schema
-- Note: Sensitive card numbers (PAN), CVV, raw passwords, and unnecessary PII
-- are strictly excluded by design.

CREATE DATABASE IF NOT EXISTS trustpay
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE trustpay;

CREATE TABLE IF NOT EXISTS admin_users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(64) NOT NULL UNIQUE,
  email VARCHAR(255) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(32) NOT NULL DEFAULT 'analyst',
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_login_at DATETIME NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS revoked_tokens (
  id INT AUTO_INCREMENT PRIMARY KEY,
  jti VARCHAR(64) NOT NULL UNIQUE,
  revoked_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS transactions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  transaction_ref VARCHAR(64) NOT NULL UNIQUE,
  time_seconds DOUBLE NOT NULL,
  amount DOUBLE NOT NULL,
  currency VARCHAR(8) NOT NULL DEFAULT 'USD',
  channel VARCHAR(32) NOT NULL DEFAULT 'CARD_ONLINE',
  merchant_name VARCHAR(128) NOT NULL DEFAULT 'General Merchant',
  features_json TEXT NOT NULL,
  created_by_user_id INT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_transactions_user FOREIGN KEY (created_by_user_id) REFERENCES admin_users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS prediction_history (
  id INT AUTO_INCREMENT PRIMARY KEY,
  transaction_id INT NOT NULL,
  model_name VARCHAR(64) NOT NULL,
  fraud_probability DOUBLE NOT NULL,
  fraud_probability_percent DOUBLE NOT NULL,
  predicted_class INT NOT NULL,
  predicted_label VARCHAR(32) NOT NULL,
  decision_threshold DOUBLE NOT NULL,
  risk_level VARCHAR(16) NOT NULL,
  suggested_action VARCHAR(255) NOT NULL,
  auto_decline_enabled BOOLEAN NOT NULL DEFAULT FALSE,
  limitations_json TEXT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_predictions_tx FOREIGN KEY (transaction_id) REFERENCES transactions(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fraud_alerts (
  id INT AUTO_INCREMENT PRIMARY KEY,
  transaction_id INT NOT NULL,
  prediction_id INT NOT NULL,
  risk_level VARCHAR(16) NOT NULL,
  status VARCHAR(24) NOT NULL DEFAULT 'OPEN',
  assigned_to_user_id INT NULL,
  reviewed_by_user_id INT NULL,
  review_notes TEXT NULL,
  reviewed_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_alerts_tx FOREIGN KEY (transaction_id) REFERENCES transactions(id) ON DELETE CASCADE,
  CONSTRAINT fk_alerts_pred FOREIGN KEY (prediction_id) REFERENCES prediction_history(id) ON DELETE CASCADE,
  CONSTRAINT fk_alerts_assigned FOREIGN KEY (assigned_to_user_id) REFERENCES admin_users(id) ON DELETE SET NULL,
  CONSTRAINT fk_alerts_reviewer FOREIGN KEY (reviewed_by_user_id) REFERENCES admin_users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS audit_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  actor_user_id INT NULL,
  actor_username VARCHAR(64) NULL,
  action VARCHAR(64) NOT NULL,
  resource_type VARCHAR(64) NULL,
  resource_id VARCHAR(64) NULL,
  details_json TEXT NULL,
  ip_address VARCHAR(64) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_audit_user FOREIGN KEY (actor_user_id) REFERENCES admin_users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS security_inspections (
  id INT AUTO_INCREMENT PRIMARY KEY,
  inspection_type VARCHAR(16) NOT NULL,
  target_summary VARCHAR(255) NOT NULL,
  safe_score DECIMAL(5,2) NOT NULL,
  verdict VARCHAR(16) NOT NULL,
  violation_count INT NOT NULL DEFAULT 0,
  violations_json TEXT NOT NULL,
  predicted_issues_json TEXT NOT NULL,
  metadata_json TEXT NULL,
  created_by_user_id INT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_inspections_user FOREIGN KEY (created_by_user_id) REFERENCES admin_users(id) ON DELETE SET NULL
) ENGINE=InnoDB;
