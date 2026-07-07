"""Общая логика конвертера криптовалют (CoinGecko API)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import requests

from config import CRYPTO_CURRENCIES, CURRENCIES, URL_COINS

CRYPTO_ALIASES = {
    "btc": "bitcoin",
    "eth": "ethereum",
    "ada": "cardano",
}

CURRENCY_ALIASES = {
    "usd": "USD",
    "eur": "EUR",
    "rub": "RUB",
    "rur": "RUB",
    "gbp": "GBP",
    "jpy": "JPY",
    "aud": "AUD",
    "cad": "CAD",
    "chf": "CHF",
    "cny": "CNY",
}


class ConverterError(Exception):
    """Ошибка при работе конвертера."""


@dataclass(frozen=True)
class RateQuote:
    crypto_id: str
    crypto_name: str
    currency_code: str
    currency_label: str
    rate: float
    timestamp: datetime


class CryptoConverter:
    def __init__(self) -> None:
        self.crypto_currencies: dict[str, str] = dict(CRYPTO_CURRENCIES)
        self.currencies: dict[str, str] = dict(CURRENCIES)

    def load_coins(self) -> None:
        try:
            response = requests.get(
                URL_COINS,
                headers={"accept": "application/json"},
                timeout=20,
            )
            response.raise_for_status()
            payload = response.json()
            self.crypto_currencies.update(
                {item["id"]: item["name"] for item in payload if "id" in item and "name" in item}
            )
        except requests.RequestException as exc:
            raise ConverterError(
                "Не удалось загрузить список криптовалют с CoinGecko."
            ) from exc

    def crypto_names(self) -> list[str]:
        return list(self.crypto_currencies.values())

    def currency_names(self) -> list[str]:
        return list(self.currencies.values())

    def coins_count(self) -> int:
        return len(self.crypto_currencies)

    def search_cryptos(self, query: str, limit: int = 20) -> list[tuple[str, str]]:
        needle = query.strip().lower()
        if not needle:
            return []

        matches: list[tuple[str, str]] = []
        for coin_id, name in self.crypto_currencies.items():
            if needle in coin_id or needle in name.lower():
                matches.append((coin_id, name))
        matches.sort(key=lambda item: item[1].lower())
        return matches[:limit]

    def get_crypto_page(
        self,
        page: int,
        page_size: int = 25,
    ) -> tuple[list[tuple[str, str]], int, int]:
        items = sorted(self.crypto_currencies.items(), key=lambda item: item[1].lower())
        total = len(items)
        total_pages = max(1, (total + page_size - 1) // page_size)
        page = max(1, min(page, total_pages))
        start = (page - 1) * page_size
        return items[start : start + page_size], page, total_pages

    def format_crypto_page(self, page: int, page_size: int = 25) -> str:
        items, current_page, total_pages = self.get_crypto_page(page, page_size)
        lines = [f"{coin_id} — {name}" for coin_id, name in items]
        return (
            f"Загружено криптовалют: {self.coins_count()} (CoinGecko)\n"
            f"Страница {current_page}/{total_pages}:\n\n"
            + "\n".join(lines)
            + "\n\n/search <имя> — поиск\n"
            "/rate <id> <валюта> — курс, например: /rate bitcoin rub"
        )

    def format_crypto_search(self, query: str, limit: int = 20) -> str:
        matches = self.search_cryptos(query, limit=limit)
        if not matches:
            return f"По запросу «{query}» ничего не найдено."

        lines = [f"{coin_id} — {name}" for coin_id, name in matches]
        suffix = ""
        if len(matches) == limit:
            suffix = "\n\nПоказаны первые 20 совпадений. Уточните запрос."
        return (
            f"Найдено по запросу «{query}\":\n\n"
            + "\n".join(lines)
            + suffix
            + "\n\n/rate <id> <валюта> — получить курс"
        )

    def resolve_crypto_id(self, value: str) -> str:
        query = value.strip().lower()
        if not query:
            raise ConverterError("Укажите криптовалюту.")

        if query in CRYPTO_ALIASES:
            return CRYPTO_ALIASES[query]

        if query in self.crypto_currencies:
            return query

        for coin_id, name in self.crypto_currencies.items():
            if name.lower() == query:
                return coin_id

        raise ConverterError(f"Криптовалюта «{value}» не найдена.")

    def resolve_currency_code(self, value: str) -> str:
        query = value.strip()
        if not query:
            raise ConverterError("Укажите валюту.")

        upper = query.upper()
        if upper in self.currencies:
            return upper

        lower = query.lower()
        if lower in CURRENCY_ALIASES:
            return CURRENCY_ALIASES[lower]

        for code, name in self.currencies.items():
            if name.lower() == lower:
                return code

        raise ConverterError(f"Валюта «{value}» не найдена.")

    def resolve_currency_code_by_name(self, currency_name: str) -> str:
        for code, name in self.currencies.items():
            if name == currency_name:
                return code
        return "USD"

    def get_rate(self, crypto_query: str, currency_query: str) -> RateQuote:
        crypto_id = self.resolve_crypto_id(crypto_query)
        currency_code = self.resolve_currency_code(currency_query)
        return self.get_rate_by_codes(crypto_id, currency_code)

    def get_rate_by_codes(self, crypto_id: str, currency_code: str) -> RateQuote:
        currency_code = currency_code.upper()
        url = (
            "https://api.coingecko.com/api/v3/simple/price"
            f"?ids={crypto_id}&vs_currencies={currency_code.lower()}"
        )

        try:
            response = requests.get(url, timeout=20)
            response.raise_for_status()
            payload = response.json()
        except requests.RequestException as exc:
            raise ConverterError("Не удалось получить курс. Попробуйте позже.") from exc

        if crypto_id not in payload or not payload[crypto_id]:
            raise ConverterError("Нет данных о курсе для выбранной пары.")

        rates = payload[crypto_id]
        rate_key = next(iter(rates))
        rate_value = float(rates[rate_key])

        return RateQuote(
            crypto_id=crypto_id,
            crypto_name=self.crypto_currencies.get(crypto_id, crypto_id),
            currency_code=currency_code,
            currency_label=self.currencies.get(currency_code, currency_code),
            rate=rate_value,
            timestamp=datetime.now(),
        )

    def format_quote(self, quote: RateQuote) -> str:
        return (
            f"Курс {quote.crypto_name} ({quote.crypto_id.upper()})\n"
            f"к {quote.currency_label} ({quote.currency_code}): {quote.rate:,.6f}\n"
            f"Обновлено: {quote.timestamp.strftime('%d.%m.%Y %H:%M')}"
        )
