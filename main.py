"""Десктоп-конвертер криптовалют через API CoinGecko."""

from __future__ import annotations

from datetime import datetime
from tkinter import Button, Event, PhotoImage, StringVar, Tk, messagebox as mb
from tkinter import ttk

import requests

from config import (
    BUTTON_TEXT,
    CRYPTO_CURRENCIES,
    CRYPTO_CURRENCY_LABEL_TEXT,
    CURRENCIES,
    CURRENCY_LABEL_TEXT,
    DEFAULT_CRYPTO,
    DEFAULT_CURRENCY_NAME,
    DEFAULT_FONT,
    ENABLE_DB,
    MAIN_WINDOW_GEOMETRY,
    MAIN_WINDOW_TITLE,
    MAIN_WINDOW_TITLE_ICON,
    URL_COINS,
)
from db_logger import create_table, insert_data

crypto_currencies: dict[str, str] = dict(CRYPTO_CURRENCIES)
currencies: dict[str, str] = dict(CURRENCIES)

crypto_id = DEFAULT_CRYPTO
currency_name = DEFAULT_CURRENCY_NAME


def setup_cryptocurrencies() -> None:
    try:
        api_response = requests.get(URL_COINS, headers={"accept": "application/json"}, timeout=15)
        api_response.raise_for_status()
        response_json = api_response.json()
        crypto_currencies.update({item["id"]: item["name"] for item in response_json})
    except (requests.RequestException, ValueError, KeyError) as exc:
        mb.showerror(
            "Ошибка при загрузке списка криптовалют",
            f"Не удалось загрузить данные с CoinGecko.\n{exc}",
        )


def get_crypto(_event: Event) -> None:
    global crypto_id
    selected_name = combo_crypto.get()
    for coin_id, name in crypto_currencies.items():
        if name == selected_name:
            crypto_id = coin_id
            break


def get_currency(_event: Event) -> None:
    global currency_name
    currency_name = combo_currency.get()


def get_currency_code() -> str:
    for code, name in currencies.items():
        if name == currency_name:
            return code
    return "USD"


def get_rate() -> dict:
    currency_code = get_currency_code().lower()
    url = (
        "https://api.coingecko.com/api/v3/simple/price"
        f"?ids={crypto_id}&vs_currencies={currency_code}"
    )
    api_response = requests.get(url, timeout=15)
    api_response.raise_for_status()
    return api_response.json()


def show_rate() -> None:
    try:
        rate_data = get_rate()
        if not rate_data or crypto_id not in rate_data:
            mb.showerror("Ошибка", "Нет данных о курсе для выбранной пары.")
            lbl.config(text="")
            return

        rates = rate_data[crypto_id]
        if not rates:
            mb.showerror("Ошибка", "По этой криптовалюте нет информации о курсе.")
            lbl.config(text="")
            return

        currency_code, rate = next(iter(rates.items()))
        currency_label = currencies.get(currency_code.upper(), currency_code.upper())
        lbl.config(
            text=f'Курс "{crypto_id.upper()}" к\n"{currency_label}": {rate: .6f}'
        )

        now = datetime.now()
        lbl_date.config(
            text=f"Дата: {now.day:02d}.{now.month:02d}.{now.year}  "
            f"Время: {now.hour:02d}:{now.minute:02d}"
        )

        if not insert_data(crypto_id, currency_code, rate, now):
            mb.showerror("База данных", "Не удалось сохранить запрос в базу данных.")
    except requests.RequestException as exc:
        mb.showerror("Ошибка", f"Не удалось получить курс.\n{exc}")
        lbl.config(text="")


def set_window_icon(root: Tk) -> None:
    if not MAIN_WINDOW_TITLE_ICON.exists():
        return
    try:
        icon = PhotoImage(file=str(MAIN_WINDOW_TITLE_ICON))
        root.iconphoto(False, icon)
        root._icon_ref = icon  # noqa: SLF001 — держим ссылку для Tkinter
    except Exception as exc:
        print(f"[ui] Иконка не загружена: {exc}")


setup_cryptocurrencies()

root = Tk()
root.title(MAIN_WINDOW_TITLE)
set_window_icon(root)
root.geometry(MAIN_WINDOW_GEOMETRY)

combo_crypto_var = StringVar(value=crypto_currencies.get(DEFAULT_CRYPTO, "BITCOIN"))
ttk.Label(text=CRYPTO_CURRENCY_LABEL_TEXT, font=DEFAULT_FONT).pack(pady=10)
combo_crypto = ttk.Combobox(
    root,
    textvariable=combo_crypto_var,
    values=list(crypto_currencies.values()),
    font=DEFAULT_FONT,
)
combo_crypto.pack(pady=10)
combo_crypto.bind("<<ComboboxSelected>>", get_crypto)

combo_currency_var = StringVar(value=DEFAULT_CURRENCY_NAME)
ttk.Label(text=CURRENCY_LABEL_TEXT, font=DEFAULT_FONT).pack(pady=10)
combo_currency = ttk.Combobox(
    root,
    textvariable=combo_currency_var,
    values=list(currencies.values()),
    font=DEFAULT_FONT,
)
combo_currency.pack(pady=10)
combo_currency.bind("<<ComboboxSelected>>", get_currency)

lbl = ttk.Label(root, font=DEFAULT_FONT)
lbl.pack(pady=10)

btn = Button(root, text=BUTTON_TEXT, font=DEFAULT_FONT, command=show_rate)
btn.pack(pady=10, anchor="s")

lbl_date = ttk.Label(root, font=DEFAULT_FONT)
lbl_date.pack(pady=10)

if ENABLE_DB:
    create_table()
else:
    print("[info] Режим без БД. Чтобы включить логирование, задайте ENABLE_DB=true в .env")

root.mainloop()
