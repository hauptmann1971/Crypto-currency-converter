CREATE TABLE IF NOT EXISTS crypto_currency (
    id INT AUTO_INCREMENT PRIMARY KEY,
    crypto_name VARCHAR(50) NOT NULL,
    currency_name VARCHAR(10) NOT NULL,
    exchange_rate DECIMAL(20, 8) NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    INDEX idx_crypto_currency (crypto_name, currency_name)
);
