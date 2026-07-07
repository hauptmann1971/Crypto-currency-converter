"""Опциональное логирование запросов курсов в MySQL."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from config import DB_CONFIG, ENABLE_DB

if TYPE_CHECKING:
    import mysql.connector
    from mysql.connector import Error


def create_table() -> None:
    if not ENABLE_DB:
        return

    import mysql.connector
    from mysql.connector import Error

    conn = None
    cursor = None
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS crypto_currency (
                id INT AUTO_INCREMENT PRIMARY KEY,
                crypto_name VARCHAR(50) NOT NULL,
                currency_name VARCHAR(10) NOT NULL,
                exchange_rate DECIMAL(20, 8) NOT NULL,
                timestamp TIMESTAMP NOT NULL,
                INDEX idx_crypto_currency (crypto_name, currency_name)
            );
            """
        )
        conn.commit()
    except Error as exc:
        print(f"[db] Ошибка при создании таблицы: {exc}")
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def insert_data(
    crypto_name: str,
    currency_name: str,
    exchange_rate: float,
    current_time: datetime,
) -> bool:
    if not ENABLE_DB:
        return True

    import mysql.connector
    from mysql.connector import Error

    try:
        with mysql.connector.connect(**DB_CONFIG) as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO crypto_currency
                        (crypto_name, currency_name, exchange_rate, timestamp)
                    VALUES (%s, %s, %s, %s);
                    """,
                    (crypto_name, currency_name, exchange_rate, current_time),
                )
                conn.commit()
        return True
    except Error as exc:
        print(f"[db] Ошибка при записи: {exc}")
        return False
