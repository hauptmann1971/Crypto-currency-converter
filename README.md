# Конвертер криптовалют

Python-проект: актуальный курс криптовалюты к фиатной валюте через [CoinGecko API](https://www.coingecko.com/).

**Два интерфейса, одна логика:**
- `bot.py` — Telegram-бот
- `main.py` — десктоп (PySide6)

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## Возможности

- загрузка списка криптовалют с CoinGecko API;
- запрос курса по паре «крипта + валюта»;
- Telegram-бот с командами `/rate`, `/crypto`, `/search`, `/fiat`;
- десктопное приложение на PySide6;
- опциональное сохранение истории запросов в MySQL.

## Стек

- **Python 3.8+**
- **aiogram 3** — Telegram-бот
- **PySide6** — десктопный интерфейс
- **requests** — HTTP-запросы к API
- **mysql-connector-python** — логирование в БД (опционально)
- **python-dotenv** — конфигурация через `.env`

## Быстрый старт

```bash
git clone https://github.com/hauptmann1971/Crypto-currency-converter.git
cd Crypto-currency-converter
python -m venv venv

# Windows
venv\Scripts\activate

pip install -r requirements.txt
copy .env.example .env
```

### Telegram-бот

1. Создайте бота у [@BotFather](https://t.me/BotFather) и получите токен.
2. Добавьте в `.env`:
   ```
   TELEGRAM_BOT_TOKEN=ваш_токен
   ```
3. Запуск:
   ```bash
   python bot.py
   ```

**Команды бота:**

| Команда | Пример |
|---|---|
| `/rate <крипта> <валюта>` | `/rate bitcoin rub` |
| `/crypto` | список криптовалют CoinGecko (листание кнопками) |
| `/search <имя>` | поиск криптовалюты |
| `/fiat` | список валют |
| `/help` | справка |

### Десктоп (PySide6)

```bash
python main.py
```

## Конфигурация

| Переменная | Описание | По умолчанию |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Токен бота от BotFather | — |
| `ENABLE_DB` | Включить запись в MySQL | `false` |
| `DB_HOST` | Хост MySQL | `127.0.0.1` |
| `DB_PORT` | Порт MySQL | `3306` |
| `DB_NAME` | Имя базы | `crypto_converter` |
| `DB_USER` | Пользователь | — |
| `DB_PASSWORD` | Пароль | — |

## Структура проекта

```
Crypto-currency-converter/
├── converter.py      # Общая логика (API, парсинг, форматирование)
├── bot.py            # Telegram-бот
├── gui.py            # Десктопный интерфейс (PySide6)
├── main.py           # Запуск десктопа
├── config.py         # Настройки
├── db_logger.py      # Опциональное логирование в MySQL
├── requirements.txt
└── .env.example
```

## Кейс для портфолио

| | |
|---|---|
| **Задача** | Получать и показывать актуальный курс криптовалюты |
| **Решение** | Общий модуль + Telegram-бот + десктоп на PySide6 |
| **API** | CoinGecko |
| **Дополнительно** | Опциональная запись в MySQL, деплой |

## Лицензия

MIT — свободное использование с указанием авторства.
