"""Telegram-бот конвертера криптовалют."""

from __future__ import annotations

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject
from aiogram.types import (
    BotCommand,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from config import ENABLE_DB, TELEGRAM_BOT_TOKEN
from converter import ConverterError, CryptoConverter
from db_logger import create_table, insert_data

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

converter = CryptoConverter()
dp = Dispatcher()

CRYPTO_PAGE_SIZE = 25

HELP_TEXT = (
    "Привет! Я конвертер криптовалют через CoinGecko API.\n\n"
    "Команды:\n"
    "/rate <крипта> <валюта> — курс пары\n"
    "/crypto — список криптовалют (листание кнопками)\n"
    "/search <имя> — поиск криптовалюты\n"
    "/fiat — список фиатных валют\n\n"
    "Примеры:\n"
    "  /rate bitcoin rub\n"
    "  /search solana\n"
    "  /crypto"
)


def crypto_page_keyboard(page: int, total_pages: int) -> InlineKeyboardMarkup:
    buttons: list[InlineKeyboardButton] = []
    if page > 1:
        buttons.append(
            InlineKeyboardButton(text="◀️ Назад", callback_data=f"crypto:{page - 1}")
        )
    buttons.append(
        InlineKeyboardButton(text=f"{page}/{total_pages}", callback_data="crypto:noop")
    )
    if page < total_pages:
        buttons.append(
            InlineKeyboardButton(text="Вперёд ▶️", callback_data=f"crypto:{page + 1}")
        )
    return InlineKeyboardMarkup(inline_keyboard=[buttons])


async def send_crypto_page(message: Message, page: int = 1) -> None:
    text = converter.format_crypto_page(page, page_size=CRYPTO_PAGE_SIZE)
    _, current_page, total_pages = converter.get_crypto_page(page, CRYPTO_PAGE_SIZE)
    await message.answer(
        text,
        reply_markup=crypto_page_keyboard(current_page, total_pages),
    )


@dp.message(Command("start"))
async def cmd_start(message: Message) -> None:
    await message.answer(HELP_TEXT)


@dp.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP_TEXT)


@dp.message(Command("fiat"))
async def cmd_fiat(message: Message) -> None:
    lines = [f"{code} — {name}" for code, name in converter.currencies.items()]
    await message.answer("Поддерживаемые валюты:\n" + "\n".join(lines))


@dp.message(Command("crypto"))
async def cmd_crypto(message: Message) -> None:
    await send_crypto_page(message, page=1)


@dp.message(Command("search"))
async def cmd_search(message: Message, command: CommandObject) -> None:
    if not command.args:
        await message.answer("Укажите имя или часть имени.\nПример: /search bitcoin")
        return
    await message.answer(converter.format_crypto_search(command.args))


@dp.message(Command("rate"))
async def cmd_rate(message: Message, command: CommandObject) -> None:
    if not command.args:
        await message.answer(
            "Укажите пару через пробел.\nПример: /rate bitcoin rub"
        )
        return

    parts = command.args.split()
    if len(parts) < 2:
        await message.answer(
            "Нужно два аргумента: криптовалюта и валюта.\n"
            "Пример: /rate bitcoin rub"
        )
        return

    crypto_query, currency_query = parts[0], parts[1]
    await send_rate(message, crypto_query, currency_query)


@dp.callback_query(F.data.startswith("crypto:"))
async def on_crypto_page(callback: CallbackQuery) -> None:
    if not callback.data or not callback.message:
        await callback.answer()
        return

    action = callback.data.split(":", maxsplit=1)[1]
    if action == "noop":
        await callback.answer()
        return

    page = int(action)
    text = converter.format_crypto_page(page, page_size=CRYPTO_PAGE_SIZE)
    _, current_page, total_pages = converter.get_crypto_page(page, CRYPTO_PAGE_SIZE)
    await callback.message.edit_text(
        text,
        reply_markup=crypto_page_keyboard(current_page, total_pages),
    )
    await callback.answer()


async def send_rate(message: Message, crypto_query: str, currency_query: str) -> None:
    try:
        quote = converter.get_rate(crypto_query, currency_query)
        text = converter.format_quote(quote)
        if ENABLE_DB and not insert_data(
            quote.crypto_id,
            quote.currency_code.lower(),
            quote.rate,
            quote.timestamp,
        ):
            text += "\n\n⚠️ Не удалось сохранить запрос в БД."
        await message.answer(text)
    except ConverterError as exc:
        await message.answer(f"❌ {exc}")


async def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        logger.error("Задайте TELEGRAM_BOT_TOKEN в файле .env")
        sys.exit(1)

    if ENABLE_DB:
        create_table()

    try:
        converter.load_coins()
        logger.info("Загружено криптовалют: %s", converter.coins_count())
    except ConverterError as exc:
        logger.error("%s", exc)
        sys.exit(1)

    bot = Bot(token=TELEGRAM_BOT_TOKEN)
    await bot.set_my_commands(
        [
            BotCommand(command="rate", description="Курс: /rate bitcoin rub"),
            BotCommand(command="crypto", description="Список криптовалют CoinGecko"),
            BotCommand(command="search", description="Поиск: /search ethereum"),
            BotCommand(command="fiat", description="Список фиатных валют"),
            BotCommand(command="help", description="Справка"),
        ]
    )
    logger.info("Бот запущен. Остановка: Ctrl+C")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
