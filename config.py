import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

URL_COINS = "https://api.coingecko.com/api/v3/coins/list"

CRYPTO_CURRENCIES = {
    "bitcoin": "BITCOIN",
    "ethereum": "ETHEREUM",
    "cardano": "CARDANO",
}

CURRENCIES = {
    "USD": "Американский доллар",
    "EUR": "Евро",
    "JPY": "Японская йена",
    "GBP": "Британский фунт стерлингов",
    "AUD": "Австралийский доллар",
    "CAD": "Канадский доллар",
    "CHF": "Швейцарский франк",
    "CNY": "Китайский юань",
    "RUB": "Российский рубль",
}

DEFAULT_CRYPTO = "bitcoin"
DEFAULT_CURRENCY_NAME = "Американский доллар"
MAIN_WINDOW_TITLE = "Курсы криптовалют"
MAIN_WINDOW_TITLE_ICON = BASE_DIR / "assets" / "crypto_icon.png"
MAIN_WINDOW_GEOMETRY = "500x400"
CRYPTO_CURRENCY_LABEL_TEXT = "Криптовалюта"
CURRENCY_LABEL_TEXT = "Валюта"
BUTTON_TEXT = "Получить курс"
DEFAULT_FONT = "Arial 14"

ENABLE_DB = os.getenv("ENABLE_DB", "false").lower() in ("1", "true", "yes")

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", ""),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "crypto_converter"),
}

SQL_FILE_NAME = BASE_DIR / "db_init.sql"

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")

# Webhook-режим. Если WEBHOOK_BASE_URL пуст — бот работает через polling.
WEBHOOK_BASE_URL = os.getenv("WEBHOOK_BASE_URL", "").rstrip("/")
WEBHOOK_PATH = os.getenv("WEBHOOK_PATH", "/telegram/webhook")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")
WEBHOOK_HOST = os.getenv("WEBHOOK_HOST", "127.0.0.1")
WEBHOOK_PORT = int(os.getenv("WEBHOOK_PORT", "8081") or "8081")
if WEBHOOK_BASE_URL and not WEBHOOK_PATH.startswith("/"):
    WEBHOOK_PATH = "/" + WEBHOOK_PATH
