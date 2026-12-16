# Конвертер криптовалют

Python-проект: актуальный курс криптовалюты к фиатной валюте через [CoinGecko API](https://www.coingecko.com/).

**Два интерфейса, одна логика:**
- `bot.py` — Telegram-бот → **[@romanov_crypto_currency_bot](https://t.me/romanov_crypto_currency_bot)** (живое демо)
- `main.py` — десктопное приложение (PySide6)

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## Демо

| Интерфейс | Ссылка / скриншот |
|---|---|
| Telegram-бот | [@romanov_crypto_currency_bot](https://t.me/romanov_crypto_currency_bot) |
| Десктоп | см. ниже |
| Код | [GitHub](https://github.com/hauptmann1971/Crypto-currency-converter) |

### Telegram-бот

| Меню | Топ-100 по капитализации | Курс пары |
|---|---|---|
| ![Скриншот бота](docs/screenshot_bot.jpg) | ![Топ-100](docs/screenshot_bot_top.jpg) | ![Курс](docs/screenshot_bot_rate.jpg) |

### Десктоп (PySide6)

![Скриншот десктопа](docs/screenshot_desktop.png)

---

## Возможности

- загрузка **17 000+** криптовалют с CoinGecko API;
- запрос курса по паре «криптовалюта + фиатная валюта»;
- **Telegram-бот** — команды `/rate`, `/crypto`, `/search`, `/fiat`;
- **десктоп** — окно на PySide6 с поиском по списку монет;
- опциональное сохранение истории запросов в MySQL.

---

## Стек

| Компонент | Технология |
|---|---|
| Общая логика | Python, `requests`, `converter.py` |
| Telegram-бот | aiogram 3, webhook (запасной режим — long polling) |
| Десктоп | PySide6 (Qt) |
| База данных | MySQL (опционально) |
| Конфигурация | python-dotenv, `.env` |

---

## Установка

```bash
git clone https://github.com/hauptmann1971/Crypto-currency-converter.git
cd Crypto-currency-converter
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
# source venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Windows
# cp .env.example .env   # Linux / macOS
```

---

## Telegram-бот

### Настройка

1. Создайте бота у [@BotFather](https://t.me/BotFather) и получите токен.
2. Добавьте в `.env`:
   ```
   TELEGRAM_BOT_TOKEN=ваш_токен
   ```
3. Запуск:
   ```bash
   python bot.py
   ```

Два режима работы:

- **Polling** — если `WEBHOOK_BASE_URL` не задан. При старте бот сбрасывает webhook и получает обновления через `getUpdates`. Подходит для локального запуска.
- **Webhook** — если задан `WEBHOOK_BASE_URL`. Бот поднимает локальный HTTP-сервер, регистрирует webhook в Telegram и проверяет заголовок `X-Telegram-Bot-Api-Secret-Token`.

#### Webhook на сервере

Нужны домен, указывающий на сервер, и HTTPS-сертификат (например, Let's Encrypt через certbot). Пример nginx-конфига — [`deploy/nginx-webhook.conf`](deploy/nginx-webhook.conf). В `.env`:

```
WEBHOOK_BASE_URL=https://bot.example.com
WEBHOOK_PATH=/telegram/webhook
WEBHOOK_SECRET=случайная_строка
WEBHOOK_HOST=127.0.0.1
WEBHOOK_PORT=8081
```

`WEBHOOK_SECRET` — секрет для проверки запросов от Telegram (до 256 символов `A-Z a-z 0-9 _ -`). Если `WEBHOOK_BASE_URL` не задан, бот работает через polling.

### Команды

| Команда | Описание | Пример |
|---|---|---|
| `/start`, `/help` | Справка | `/help` |
| `/rate <крипта> <валюта>` | Курс пары | `/rate bitcoin rub` |
| `/crypto` | Список монет CoinGecko (листание кнопками) | `/crypto` |
| `/search <имя>` | Поиск криптовалюты по имени или id | `/search solana` |
| `/fiat` | Список фиатных валют | `/fiat` |

### Примеры

```
/rate bitcoin rub
/rate eth usd
/rate cardano eur
/search cardano
```

### Пример ответа

```
Курс Bitcoin (BITCOIN)
к Российский рубль (RUB): 4,811,280.000000
Обновлено: 07.07.2026 14:34
```

---

## Десктопное приложение (PySide6)

### Запуск

```bash
python main.py
```

Дополнительная настройка не требуется — достаточно Python и интернета. База данных опциональна.

### Как пользоваться

1. Дождитесь загрузки списка криптовалют (строка статуса вверху).
2. Выберите **криптовалюту**:
   - начните вводить название или id (`bitcoin`, `eth`, `solana`) — список отфильтруется;
   - или откройте выпадающий список ▼ и пролистайте.
3. Выберите **фиатную валюту** (USD, EUR, RUB и др.).
4. Нажмите **«Получить курс»**.

Запрос курса выполняется в фоне — окно не зависает.

### Поддерживаемые фиатные валюты

USD, EUR, JPY, GBP, AUD, CAD, CHF, CNY, RUB.

---

## Конфигурация (`.env`)

| Переменная | Описание | По умолчанию |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Токен бота от BotFather | — |
| `WEBHOOK_BASE_URL` | Включить webhook-режим; базовый URL, например `https://bot.example.com`. Пусто = polling | — |
| `WEBHOOK_PATH` | Путь webhook | `/telegram/webhook` |
| `WEBHOOK_SECRET` | Секрет для проверки запросов Telegram | — |
| `WEBHOOK_HOST` | Локальный адрес HTTP-сервера webhook | `127.0.0.1` |
| `WEBHOOK_PORT` | Локальный порт HTTP-сервера webhook | `8081` |
| `ENABLE_DB` | Включить запись в MySQL | `false` |
| `DB_HOST` | Хост MySQL | `127.0.0.1` |
| `DB_PORT` | Порт MySQL | `3306` |
| `DB_NAME` | Имя базы | `crypto_converter` |
| `DB_USER` | Пользователь | — |
| `DB_PASSWORD` | Пароль | — |

При `ENABLE_DB=true` таблица создаётся автоматически при запуске.

---

## Структура проекта

```
Crypto-currency-converter/
├── converter.py      # Общая логика: API CoinGecko, поиск, форматирование
├── bot.py            # Telegram-бот (aiogram)
├── gui.py            # Десктопный интерфейс (PySide6)
├── main.py           # Точка входа десктопа
├── config.py         # Настройки и константы
├── db_logger.py      # Опциональное логирование в MySQL
├── db_init.sql       # SQL-схема таблицы
├── requirements.txt
├── .env.example
├── deploy/           # systemd-юнит, алерты, пример nginx для webhook
├── assets/           # Иконка приложения (опционально)
└── docs/             # Скриншоты для README
    ├── screenshot_desktop.png
    └── screenshot_bot.jpg
```

### Архитектура

```
              ┌─────────────┐
              │ converter.py│  ← CoinGecko API
              └──────┬──────┘
                     │
         ┌───────────┴───────────┐
         ▼                       ▼
    ┌─────────┐            ┌──────────┐
    │ bot.py  │            │  gui.py  │
    │Telegram │            │ PySide6  │
    └─────────┘            └──────────┘
         │                       │
         └───────────┬───────────┘
                     ▼
              ┌─────────────┐
              │ db_logger.py│  ← опционально MySQL
              └─────────────┘
```

---

## Кейс для портфолио

| | |
|---|---|
| **Задача** | Получать и показывать актуальный курс криптовалюты к фиатной валюте |
| **Решение** | Общий модуль `converter.py` + Telegram-бот + десктоп на PySide6 |
| **API** | CoinGecko (список монет, курс пары) |
| **Особенности** | Поиск по 17k монет, inline-кнопки, фоновые запросы |
| **Демо** | [@romanov_crypto_currency_bot](https://t.me/romanov_crypto_currency_bot) |
| **Срок типового бота** | 3–5 дней (под ТЗ заказчика) |

---

## Лицензия

MIT — свободное использование с указанием авторства.
