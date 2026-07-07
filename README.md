# Конвертер криптовалют

Десктоп-приложение на Python: получение актуального курса криптовалюты к фиатной валюте через [CoinGecko API](https://www.coingecko.com/).

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## Возможности

- загрузка списка криптовалют с CoinGecko API;
- выбор криптовалюты и фиатной валюты (USD, EUR, RUB и др.);
- отображение курса и времени запроса;
- опциональное сохранение истории запросов в MySQL.

## Стек

- **Python 3.8+**
- **Tkinter** — графический интерфейс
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
python main.py
```

По умолчанию приложение запускается **без базы данных** — достаточно Python и интернета.

## Конфигурация

Скопируйте пример конфигурации:

```bash
copy .env.example .env   # Windows
# cp .env.example .env   # Linux / macOS
```

| Переменная | Описание | По умолчанию |
|---|---|---|
| `ENABLE_DB` | Включить запись в MySQL | `false` |
| `DB_HOST` | Хост MySQL | `127.0.0.1` |
| `DB_PORT` | Порт MySQL | `3306` |
| `DB_NAME` | Имя базы | `crypto_converter` |
| `DB_USER` | Пользователь | — |
| `DB_PASSWORD` | Пароль | — |

При `ENABLE_DB=true` таблица создаётся автоматически при запуске.

## Структура проекта

```
Crypto-currency-converter/
├── main.py           # Точка входа, GUI
├── config.py         # Настройки и константы
├── db_logger.py      # Опциональное логирование в MySQL
├── db_init.sql       # SQL-схема таблицы
├── requirements.txt
├── .env.example
└── assets/           # Иконка приложения (опционально)
```

## Скриншоты

Добавьте скриншот главного окна в `docs/screenshot_main.png` для портфолио.

## Кейс для портфолио

| | |
|---|---|
| **Задача** | Получать и показывать актуальный курс криптовалюты к выбранной валюте |
| **Решение** | Десктоп-приложение с API CoinGecko, GUI на Tkinter |
| **Дополнительно** | Опциональная запись истории запросов в MySQL, деплой на сервер |
| **Роль** | Разработка, тестирование, настройка окружения |

## Лицензия

MIT — свободное использование с указанием авторства.
