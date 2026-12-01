"""Общая логика конвертера криптовалют (CoinGecko API)."""

from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import datetime

import requests

from config import CRYPTO_CURRENCIES, CURRENCIES, URL_COINS

TOP_COINS_URL = "https://api.coingecko.com/api/v3/coins/markets"
TOP_COINS_LIMIT = 100
TOP_COINS_TTL = 300  # секунд, после которых список топ-100 перезагружается

CRYPTO_ALIASES = {
    "btc": "bitcoin",
    "eth": "ethereum",
    "ada": "cardano",
}

# Тикеры для частых монет: в ответе показываем BTC, а не BITCOIN.
CRYPTO_SYMBOLS = {
    "bitcoin": "BTC",
    "ethereum": "ETH",
    "cardano": "ADA",
    "tether": "USDT",
    "solana": "SOL",
    "toncoin": "TON",
    "binancecoin": "BNB",
    "ripple": "XRP",
    "dogecoin": "DOGE",
    "polkadot": "DOT",
    "litecoin": "LTC",
    "tron": "TRX",
    "avalanche-2": "AVAX",
    "chainlink": "LINK",
    "shiba-inu": "SHIB",
    "usd-coin": "USDC",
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


def _ru_number(text: str) -> str:
    """'5,061,499.00' -> '5 061 499,00' (пробел в тысячах, запятая в дробях)."""
    return text.replace(",", "\x00").replace(".", ",").replace("\x00", " ")


def format_rate(value: float) -> str:
    """Курс без хвоста из шести нулей: точность зависит от величины."""
    if value >= 1000:
        raw = f"{value:,.0f}"          # 5 061 499
    elif round(value, 2) >= 1:
        # 0,99996 должно стать 1,00, а не 1,0000
        raw = f"{value:,.2f}"          # 92,45
    elif value >= 0.01:
        raw = f"{value:.4f}".rstrip("0").rstrip(".")   # 0,0241
    else:
        raw = f"{value:.8f}".rstrip("0").rstrip(".")   # 0,00001234
    return _ru_number(raw)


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
        self.top_coins: list[dict] = []
        self.top_loaded_at: float = 0.0

    def load_top_coins(self, limit: int = TOP_COINS_LIMIT) -> None:
        """Топ по капитализации: только 100 записей вместо 21 000."""
        try:
            response = requests.get(
                TOP_COINS_URL,
                params={
                    "vs_currency": "usd",
                    "order": "market_cap_desc",
                    "per_page": int(limit),
                    "page": 1,
                    "sparkline": "false",
                },
                headers={"accept": "application/json"},
                timeout=20,
            )
            response.raise_for_status()
            payload = response.json()
        except requests.RequestException as exc:
            raise ConverterError(
                "Не удалось загрузить топ монет с CoinGecko."
            ) from exc

        coins: list[dict] = []
        for item in payload:
            coin_id = item.get("id")
            if not coin_id:
                continue
            coins.append(
                {
                    "id": coin_id,
                    "symbol": (item.get("symbol") or "").upper(),
                    "name": item.get("name") or coin_id,
                    "price": float(item.get("current_price") or 0.0),
                }
            )
        if not coins:
            raise ConverterError("CoinGecko вернул пустой список топ монет.")

        # Нумеруем по позиции в выдаче (order=market_cap_desc), а не по market_cap_rank:
        # поле ранга у CoinGecko не всегда совпадает с порядком сортировки,
        # из-за чего в списке получалось «23» перед «22».
        for position, coin in enumerate(coins, start=1):
            coin["rank"] = position

        self.top_coins = coins
        self.top_loaded_at = time.time()

    def ensure_top_coins(self, max_age: int = TOP_COINS_TTL) -> None:
        """Подгружает список, если он пуст или устарел."""
        stale = (time.time() - self.top_loaded_at) > max_age
        if not self.top_coins or stale:
            self.load_top_coins()

    def top_coins_count(self) -> int:
        return len(self.top_coins)

    def get_top_page(
        self,
        page: int,
        page_size: int = 25,
    ) -> tuple[list[dict], int, int]:
        total = len(self.top_coins)
        total_pages = max(1, (total + page_size - 1) // page_size)
        page = max(1, min(page, total_pages))
        start = (page - 1) * page_size
        return self.top_coins[start : start + page_size], page, total_pages

    def format_top_page(self, page: int, page_size: int = 25) -> str:
        items, current_page, total_pages = self.get_top_page(page, page_size)
        lines: list[str] = []
        for coin in items:
            name = coin["name"]
            if len(name) > 18:
                name = name[:17] + "…"
            lines.append(
                f"{coin['rank']}. {name} ({coin['symbol']}) — ${format_rate(coin['price'])}"
            )
        return (
            f"Топ-{self.top_coins_count()} по капитализации (CoinGecko)\n"
            f"Страница {current_page}/{total_pages}:\n\n"
            + "\n".join(lines)
            + "\n\nКурс пары: /rate bitcoin rub"
        )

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
        symbol = CRYPTO_SYMBOLS.get(quote.crypto_id, quote.crypto_id.upper())
        return (
            f"Курс {quote.crypto_name} ({symbol}) → {quote.currency_code}\n"
            f"1 {symbol} = {format_rate(quote.rate)} {quote.currency_code}\n"
            f"Обновлено: {quote.timestamp.strftime('%d.%m.%Y %H:%M')}"
        )
